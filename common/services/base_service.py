from django.core.exceptions import FieldDoesNotExist, ImproperlyConfigured
from django.db import transaction
from django.db.models import Q
from django.forms.models import model_to_dict


class BaseService:
    """Common CRUD operations for model-backed services.

    Subclasses must set ``model``. ``user_field`` scopes records to their owner;
    ``members_field`` optionally grants access to related users as well. Set
    ``user_field`` to ``None`` for models scoped through another object.
    """

    model = None
    user_field = "user"
    members_field = None

    @classmethod
    def _require_model(cls):
        if cls.model is None:
            raise NotImplementedError(f"{cls.__name__} must define a model.")

    @classmethod
    def _has_user_field(cls):
        cls._require_model()
        if not cls.user_field:
            return False
        try:
            cls.model._meta.get_field(cls.user_field)
        except FieldDoesNotExist:
            return False
        return True

    @classmethod
    def get_queryset(cls, user=None):
        """Return records owned by or shared with the user when configured."""
        cls._require_model()
        queryset = cls.model._default_manager.all()
        if user is None or not getattr(user, "is_authenticated", True):
            if cls._has_user_field() or cls.members_field:
                return queryset.none()
            return queryset

        access_filter = Q()
        has_access_filter = False
        if cls._has_user_field():
            access_filter |= Q(**{cls.user_field: user})
            has_access_filter = True
        if cls.members_field:
            try:
                cls.model._meta.get_field(cls.members_field)
            except FieldDoesNotExist as error:
                raise ImproperlyConfigured(
                    f"{cls.__name__}.members_field must name a model field."
                ) from error
            access_filter |= Q(**{f"{cls.members_field}__in": [user]})
            has_access_filter = True
        if has_access_filter:
            queryset = queryset.filter(access_filter).distinct()
        return queryset

    @classmethod
    def filter_by_user(cls, user=None, pk=None):
        """Return records visible to ``user``, optionally narrowed by primary key."""
        queryset = cls.get_queryset(user)
        if pk is not None:
            queryset = queryset.filter(pk=pk)
        return queryset

    @classmethod
    def get_all(cls, user=None):
        return cls.filter_by_user(user)

    @classmethod
    def get_by_id(cls, pk, user=None):
        return cls.filter_by_user(user, pk=pk).get()

    @classmethod
    @transaction.atomic
    def create(cls, form, user=None, **kwargs):
        """Save a validated ModelForm, including many-to-many relations."""
        cls._require_model()
        instance = form.save(commit=False)
        cls._assign_user(instance, user)
        instance.save()
        if hasattr(form, "save_m2m"):
            form.save_m2m()
        return instance

    @classmethod
    @transaction.atomic
    def update(cls, form, instance, user=None):
        """Save a validated ModelForm while preserving owner scoping."""
        cls._require_model()
        if not isinstance(instance, cls.model):
            raise TypeError(f"Expected an instance of {cls.model.__name__}.")
        updated_instance = form.save(commit=False)
        cls._assign_user(updated_instance, user)
        updated_instance.save()
        if hasattr(form, "save_m2m"):
            form.save_m2m()
        return updated_instance

    @classmethod
    @transaction.atomic
    def patch(cls, instance, data, user=None):
        """Update a subset of concrete model fields from a dictionary."""
        cls._require_model()
        if not isinstance(instance, cls.model):
            raise TypeError(f"Expected an instance of {cls.model.__name__}.")
        if not isinstance(data, dict):
            raise ValueError("data must be a dictionary.")

        allowed_fields = {
            field.name: field
            for field in cls.model._meta.concrete_fields
            if not field.primary_key and field.name != cls.user_field
        }
        update_fields = []
        for name, value in data.items():
            field = allowed_fields.get(name)
            if field is None:
                raise ValueError(f"'{name}' is not an editable field on {cls.model.__name__}.")
            # Foreign-key forms and JSON payloads commonly provide the related
            # object's primary key rather than a model instance.
            setattr(instance, field.attname if field.is_relation else name, value)
            update_fields.append(name)

        cls._assign_user(instance, user)
        if cls._has_user_field() and cls.user_field not in update_fields:
            update_fields.append(cls.user_field)
        if update_fields:
            instance.save(update_fields=update_fields)
        return instance

    @classmethod
    @transaction.atomic
    def delete(cls, instance):
        cls._require_model()
        if not isinstance(instance, cls.model):
            raise TypeError(f"Expected an instance of {cls.model.__name__}.")
        instance.delete()

    @classmethod
    def _assign_user(cls, instance, user):
        if not cls._has_user_field():
            return instance
        if user is None or not getattr(user, "is_authenticated", True):
            raise ValueError(f"A user is required to create or update {cls.model.__name__}.")
        setattr(instance, cls.user_field, user)
        return instance

    @classmethod
    def verify_user_field(cls, instance, user):
        """Assign the owner field when this model has one."""
        return cls._assign_user(instance, user)

    @classmethod
    def instance_to_form(cls, instance, form_class, **kwargs):
        """Initialize a form with an instance's editable model values."""
        cls._require_model()
        if not isinstance(instance, cls.model):
            raise TypeError(f"Expected an instance of {cls.model.__name__}.")
        values = model_to_dict(instance)
        values.pop("id", None)
        values.pop(cls.user_field, None)
        return form_class(data=values, instance=instance, **kwargs)
