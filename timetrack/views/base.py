from common.views import BaseView


class TimeTrackModelFormView(BaseView):
    page_titles = {}
    form_descriptions = {}
    form_cancel_urls = {}
    form_submit_labels = {}
    object_context_name = None
    form_uses_user = False

    def get_form_kwargs(self, data=None, files=None, instance=None):
        kwargs = super().get_form_kwargs(data=data, files=files, instance=instance)
        if self.form_uses_user:
            kwargs['user'] = self.request.user
        return kwargs

    def render_action(self, request, action, context):
        if action in self.page_titles:
            context['page_title'] = self.page_titles[action]
        if action in self.form_descriptions:
            context['form_description'] = self.form_descriptions[action]
        if action in self.form_cancel_urls:
            context['form_cancel_url'] = self.form_cancel_urls[action]
        if action in self.form_submit_labels:
            context['form_submit_label'] = self.form_submit_labels[action]
        if self.object_context_name and 'object' in context:
            context[self.object_context_name] = context['object']
        return super().render_action(request, action, context)
