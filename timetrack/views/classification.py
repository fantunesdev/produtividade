from collections import defaultdict

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views import View

from timetrack.forms import ConceptForm, LabelTreeForm, LabelTreeRelationForm
from timetrack.models import Concept, LabelTree, LabelTreeRelation
from timetrack.services import ConceptService, LabelTreeService
from timetrack.views.base import TimeTrackModelFormView


def build_tree_branches(relations):
    children = defaultdict(set)
    names = {}
    node_ids, specific_ids = set(), set()
    for relation in relations:
        broad_id, specific_id = relation.related_label_id, relation.source_label_id
        names[broad_id] = relation.related_label.name
        names[specific_id] = relation.source_label.name
        children[broad_id].add(specific_id)
        node_ids.update((broad_id, specific_id))
        specific_ids.add(specific_id)

    def build_node(label_id, ancestors):
        descendants = []
        for child_id in sorted(children[label_id], key=lambda item: (names[item].casefold(), item)):
            if child_id not in ancestors:
                descendants.append(build_node(child_id, ancestors | {child_id}))
        return {'id': label_id, 'name': names[label_id], 'children': descendants}

    roots = sorted(node_ids - specific_ids, key=lambda item: (names[item].casefold(), item))
    if not roots:
        roots = sorted(node_ids, key=lambda item: (names[item].casefold(), item))
    return [build_node(root_id, {root_id}) for root_id in roots]


class ConceptView(TimeTrackModelFormView):
    form_uses_user = True
    model, service, form_class = Concept, ConceptService, ConceptForm
    success_url = 'timetrack:concept_list'
    template_names = {
        'list': 'timetrack/concepts/list.html', 'create': 'timetrack/base/form.html',
        'update': 'timetrack/base/form.html', 'delete': 'timetrack/concepts/confirm_delete.html',
    }
    page_titles = {'create': 'Novo conceito', 'update': 'Editar conceito'}
    form_cancel_urls = {'create': 'timetrack:concept_list', 'update': 'timetrack:concept_list'}
    form_submit_labels = {'create': 'Salvar conceito', 'update': 'Salvar alterações'}
    object_context_name = 'concept'

    def get_form_kwargs(self, data=None, files=None, instance=None):
        kwargs = super().get_form_kwargs(data, files, instance)
        kwargs['user'] = self.request.user
        return kwargs


class LabelTreeView(TimeTrackModelFormView):
    form_uses_user = True
    model, service, form_class = LabelTree, LabelTreeService, LabelTreeForm
    success_url = 'timetrack:tree_list'
    template_names = {
        'list': 'timetrack/trees/list.html', 'create': 'timetrack/base/form.html',
        'update': 'timetrack/base/form.html', 'delete': 'timetrack/trees/confirm_delete.html',
        'detail': 'timetrack/trees/detail.html',
    }
    page_titles = {'create': 'Nova árvore de etiquetas', 'update': 'Editar árvore de etiquetas'}
    form_cancel_urls = {'create': 'timetrack:tree_list', 'update': 'timetrack:tree_list'}
    form_submit_labels = {'create': 'Salvar árvore', 'update': 'Salvar alterações'}
    object_context_name = 'tree'

    def get_form_kwargs(self, data=None, files=None, instance=None):
        kwargs = super().get_form_kwargs(data, files, instance)
        kwargs['user'] = self.request.user
        return kwargs

    def render_action(self, request, action, context):
        if action == 'detail':
            tree = context['object']
            relations = tree.relations.select_related('source_label', 'related_label')
            context.update({
                'tree': tree,
                'relations': relations,
                'tree_branches': build_tree_branches(relations),
            })
            context.setdefault('form', LabelTreeRelationForm(user=request.user, tree=tree))
        return super().render_action(request, action, context)

    def detail(self, request, *args, **kwargs):
        tree = self.get_object(request, kwargs)
        if request.method == 'POST':
            form = LabelTreeRelationForm(request.POST, user=request.user, tree=tree)
            if form.is_valid():
                relation = form.save(commit=False)
                relation.tree = tree
                relation.save()
                return redirect('timetrack:tree_detail', pk=tree.pk)
            return self.render_action(request, 'detail', {
                'object': tree, 'form': form,
                'relations': tree.relations.select_related('source_label', 'related_label'),
            })
        return super().detail(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if self.action == 'detail':
            return self.detail(request, *args, **kwargs)
        return super().post(request, *args, **kwargs)


class TreeRelationDeleteView(LoginRequiredMixin, View):
    login_url = '/login/'

    def post(self, request, pk, relation_id):
        tree = get_object_or_404(LabelTreeService.get_queryset(request.user), pk=pk)
        get_object_or_404(LabelTreeRelation, pk=relation_id, tree=tree).delete()
        return redirect('timetrack:tree_detail', pk=tree.pk)
