from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ImproperlyConfigured, ObjectDoesNotExist, ValidationError
from django.db.models.deletion import ProtectedError
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views import View


class BaseView(LoginRequiredMixin, View):
    """Reusable template-based CRUD view for a model and its service.

    Mount one action per URL, for example:
    ``ContextView.as_view(action="list")``. Subclasses configure ``model``,
    ``service`` and usually ``form_class`` and ``success_url``.
    """

    action = None
    model = None
    service = None
    form_class = None
    user_field = "user"
    success_url = None
    template_names = {}
    pk_url_kwarg = "pk"
    login_url = "/login/"

    actions = {"list", "create", "detail", "update", "delete"}

    def dispatch(self, request, *args, **kwargs):
        if self.model is None:
            raise ImproperlyConfigured(f"{self.__class__.__name__} must define model.")
        if self.service is None:
            raise ImproperlyConfigured(f"{self.__class__.__name__} must define service.")
        if self.action not in self.actions:
            raise ImproperlyConfigured(
                f"Set action to one of: {', '.join(sorted(self.actions))}."
            )
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        handlers = {
            "list": self.list,
            "create": self.create,
            "detail": self.detail,
            "update": self.update,
            "delete": self.delete,
        }
        return handlers[self.action](request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        handlers = {"create": self.create, "update": self.update, "delete": self.delete}
        handler = handlers.get(self.action)
        if handler is None:
            return HttpResponseNotAllowed(["GET"])
        return handler(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        objects = self.service.get_all(self.get_service_user(request))
        return self.render_action(
            request,
            "list",
            {"object_list": objects, "objects": objects},
        )

    def create(self, request, *args, **kwargs):
        form = self.get_form()
        if request.method == "POST":
            form = self.get_form(data=request.POST, files=request.FILES)
            if form.is_valid():
                try:
                    self.service.create(form, user=self.get_service_user(request))
                except ValidationError as error:
                    form.add_error(None, error)
                else:
                    return redirect(self.get_success_url())
        return self.render_action(request, "create", {"form": form})

    def detail(self, request, *args, **kwargs):
        instance = self.get_object(request, kwargs)
        return self.render_action(request, "detail", {"object": instance})

    def update(self, request, *args, **kwargs):
        instance = self.get_object(request, kwargs)
        form = self.get_form(instance=instance)
        if request.method == "POST":
            form = self.get_form(data=request.POST, files=request.FILES, instance=instance)
            if form.is_valid():
                try:
                    self.service.update(form, instance, user=self.get_service_user(request))
                except ValidationError as error:
                    form.add_error(None, error)
                else:
                    return redirect(self.get_success_url())
        return self.render_action(request, "update", {"form": form, "object": instance})

    def delete(self, request, *args, **kwargs):
        instance = self.get_object(request, kwargs)
        if request.method == "POST":
            try:
                self.service.delete(instance)
            except (ValidationError, ProtectedError) as error:
                return self.render_action(
                    request,
                    "delete",
                    {"object": instance, "error": error},
                )
            return redirect(self.get_success_url())
        return self.render_action(request, "delete", {"object": instance})

    def get_service_user(self, request):
        if not self.user_field:
            return None
        user = request.user
        return user if getattr(user, "is_authenticated", False) else None

    def get_form_class(self):
        if self.form_class is None:
            raise ImproperlyConfigured(f"{self.__class__.__name__} must define form_class.")
        return self.form_class

    def get_form(self, data=None, files=None, instance=None):
        return self.get_form_class()(**self.get_form_kwargs(data=data, files=files, instance=instance))

    def get_form_kwargs(self, data=None, files=None, instance=None):
        kwargs = {"instance": instance}
        if data is not None:
            kwargs["data"] = data
        if files is not None:
            kwargs["files"] = files
        return kwargs

    def get_object(self, request, url_kwargs):
        pk = url_kwargs.get(self.pk_url_kwarg)
        if pk is None:
            raise Http404
        try:
            return self.service.get_by_id(pk, self.get_service_user(request))
        except (ObjectDoesNotExist, ValueError) as error:
            raise Http404 from error

    def get_template_name(self, action):
        configured = self.template_names.get(action)
        if configured:
            return configured
        model_name = slugify(self.model._meta.model_name).replace("-", "_")
        return f"{self.model._meta.app_label}/{model_name}_{action}.html"

    def render_action(self, request, action, context):
        return render(
            request,
            self.get_template_name(action),
            {"action": action, "model": self.model, **context},
        )

    def get_success_url(self):
        if not self.success_url:
            raise ImproperlyConfigured(
                f"{self.__class__.__name__} must define success_url for create, update, and delete."
            )
        if self.success_url.startswith(("/", "http://", "https://")):
            return self.success_url
        return reverse(self.success_url)
