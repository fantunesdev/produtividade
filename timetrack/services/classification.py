from collections import defaultdict

from common.models import Label
from timetrack.models import Concept, LabelTreeRelation
from timetrack.services.label import LabelService


class ClassificationService:
    """Calculates effective labels and Concepts from current user configuration."""

    @classmethod
    def effective_labels(cls, entry):
        direct = set(entry.labels.all())
        if not direct:
            return direct
        relation_rows = LabelTreeRelation.objects.filter(tree__owner=entry.user).values_list(
            'tree_id', 'source_label_id', 'related_label_id',
        )
        graphs = defaultdict(lambda: defaultdict(set))
        for tree_id, source, target in relation_rows:
            graphs[tree_id][source].add(target)
        direct_ids = {label.pk for label in direct}
        visited = set(direct_ids)
        for graph in graphs.values():
            pending = [label.pk for label in direct]
            tree_visited = set(pending)
            while pending:
                for target in graph.get(pending.pop(), ()):
                    if target in tree_visited:
                        continue
                    tree_visited.add(target)
                    visited.add(target)
                    pending.append(target)
        result = set(direct)
        result.update(Label.objects.filter(pk__in=visited - direct_ids))
        return result

    @classmethod
    def effective_concepts(cls, entry):
        label_ids = [label.pk for label in cls.effective_labels(entry)]
        mapped = Concept.objects.filter(owner=entry.user, labels__pk__in=label_ids)
        return set(entry.concepts.filter(owner=entry.user)) | set(mapped.distinct())

    @classmethod
    def accessible_labels(cls, user):
        return LabelService.get_queryset(user)
