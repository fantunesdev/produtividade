(() => {
    const dialog = document.getElementById('new-label-dialog');
    const labelForm = document.querySelector('[data-quick-label-form]');
    const getLabelList = () => document.querySelector('.tt-label-field [id="id_labels"]');

    const initializePickers = () => {
        document.querySelectorAll('[data-label-picker]').forEach(picker => {
            if (picker.dataset.initialized) return;
            picker.dataset.initialized = 'true';
            const list = picker.querySelector('#id_labels');
            const filter = picker.querySelector('[data-label-filter]');
            if (!list || !filter) return;
            const form = picker.closest('form');
            const readConfig = id => {
                try {
                    return JSON.parse(document.getElementById(id)?.textContent || '[]');
                } catch (error) {
                    return [];
                }
            };
            const treeEdges = readConfig('timetrack-label-tree-edges');
            const conceptLinks = readConfig('timetrack-label-concepts');
            const emptyMessage = document.createElement('p');
            emptyMessage.className = 'tt-label-filter-empty';
            emptyMessage.textContent = 'Nenhuma etiqueta encontrada.';
            emptyMessage.hidden = true;
            list.after(emptyMessage);

            const getOptions = () => Array.from(list.querySelectorAll('input[type="checkbox"]'))
                .map(checkbox => {
                    const choice = checkbox.closest('label');
                    const item = checkbox.closest('li') || choice?.parentElement || checkbox.parentElement;
                    if (choice && !choice.dataset.labelName) {
                        choice.dataset.labelName = Array.from(choice.childNodes)
                            .filter(node => node.nodeType === Node.TEXT_NODE)
                            .map(node => node.textContent).join('').trim() || choice.textContent.trim();
                    }
                    return {checkbox, choice, item};
                })
                .filter(option => option.choice && option.item);

            const getDerivedLabelIds = directIds => {
                const treeGraphs = new Map();
                treeEdges.forEach(({tree_id, source_label_id, related_label_id}) => {
                    const treeKey = String(tree_id);
                    if (!treeGraphs.has(treeKey)) treeGraphs.set(treeKey, new Map());
                    const graph = treeGraphs.get(treeKey);
                    const source = String(source_label_id);
                    if (!graph.has(source)) graph.set(source, new Set());
                    graph.get(source).add(String(related_label_id));
                });

                const effective = new Set(directIds);
                treeGraphs.forEach(graph => {
                    const visited = new Set(directIds);
                    const pending = [...directIds];
                    while (pending.length) {
                        const source = pending.pop();
                        (graph.get(source) || []).forEach(target => {
                            if (visited.has(target)) return;
                            visited.add(target);
                            effective.add(target);
                            pending.push(target);
                        });
                    }
                });
                directIds.forEach(id => effective.delete(id));
                return effective;
            };

            const updateDerivedConcepts = effectiveLabelIds => {
                const derivedConcepts = new Map();
                conceptLinks.forEach(link => {
                    if (effectiveLabelIds.has(String(link.label_id))) {
                        derivedConcepts.set(String(link.concept_id), link['concept__name']);
                    }
                });
                const directConceptIds = new Set(Array.from(
                    form?.querySelectorAll('#id_concepts input[type="checkbox"]:checked') || [],
                ).map(input => String(input.value)));
                directConceptIds.forEach(id => derivedConcepts.delete(id));

                const conceptsList = form?.querySelector('#id_concepts');
                conceptsList?.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
                    const choice = checkbox.closest('label');
                    if (!choice) return;
                    const option = checkbox.closest('li') || choice.parentElement;
                    const isDerived = derivedConcepts.has(String(checkbox.value)) && !checkbox.checked;
                    if (option) option.hidden = isDerived;
                });
            };

            const updateTreePaths = directOptions => {
                const pathContainer = form?.querySelector('[data-tree-paths]');
                if (!pathContainer) return;
                pathContainer.replaceChildren();
                const trees = new Map();
                treeEdges.forEach(edge => {
                    const treeId = String(edge.tree_id);
                    if (!trees.has(treeId)) trees.set(treeId, new Map());
                    const parents = trees.get(treeId);
                    const sourceId = String(edge.source_label_id);
                    if (!parents.has(sourceId)) parents.set(sourceId, []);
                    parents.get(sourceId).push({
                        id: String(edge.related_label_id),
                        name: edge['related_label__name'],
                    });
                });

                const paths = new Map();
                trees.forEach(parents => {
                    directOptions.forEach(({checkbox, choice}) => {
                        const walkUp = (labelId, pathIds, pathNames) => {
                            const ancestors = parents.get(labelId) || [];
                            if (!ancestors.length && pathIds.length > 1) {
                                const key = [...pathIds].reverse().join('/');
                                paths.set(key, [...pathNames].reverse());
                                return;
                            }
                            ancestors.forEach(parent => {
                                if (pathIds.includes(parent.id)) return;
                                walkUp(parent.id, [...pathIds, parent.id], [...pathNames, parent.name]);
                            });
                        };
                        walkUp(String(checkbox.value), [String(checkbox.value)], [choice.dataset.labelName]);
                    });
                });

                if (!paths.size) {
                    const message = document.createElement('p');
                    message.textContent = directOptions.length
                        ? 'Nenhuma associação de árvore para as etiquetas selecionadas.'
                        : 'Selecione etiquetas para ver as associações das árvores.';
                    pathContainer.append(message);
                    return;
                }

                Array.from(paths.values())
                    .sort((a, b) => a.join(' > ').localeCompare(b.join(' > '), 'pt-BR'))
                    .forEach(path => {
                        const line = document.createElement('div');
                        line.className = 'tt-tree-path';
                        path.forEach((name, index) => {
                            if (index) {
                                const separator = document.createElement('span');
                                separator.className = 'tt-tree-path-separator';
                                separator.textContent = '>';
                                line.append(separator);
                            }
                            const label = document.createElement('span');
                            label.textContent = name;
                            line.append(label);
                        });
                        pathContainer.append(line);
                    });
            };

            const update = () => {
                const query = filter.value.trim().toLocaleLowerCase('pt-BR');
                let visibleCount = 0;
                const options = getOptions();
                const directIds = new Set(options.filter(option => option.checkbox.checked)
                    .map(option => String(option.checkbox.value)));
                const derivedIds = getDerivedLabelIds(directIds);
                options.forEach(({checkbox, choice, item}) => {
                    const matches = choice.dataset.labelName.toLocaleLowerCase('pt-BR').includes(query);
                    item.hidden = !matches;
                    if (matches) visibleCount += 1;
                    const isDerived = derivedIds.has(String(checkbox.value)) && !checkbox.checked;
                    choice.classList.toggle('tt-label-choice-selected', checkbox.checked || isDerived);
                    choice.classList.toggle('tt-label-choice-derived', isDerived);
                });
                emptyMessage.hidden = visibleCount !== 0;
                const effectiveLabelIds = new Set([...directIds, ...derivedIds]);
                updateDerivedConcepts(effectiveLabelIds);
                updateTreePaths(options.filter(option => option.checkbox.checked));
            };
            list.addEventListener('change', update);
            form?.addEventListener('change', update);
            filter.addEventListener('input', update);
            picker.updateLabelChoices = update;
            update();
        });
    };

    document.addEventListener('DOMContentLoaded', initializePickers);
    window.addEventListener('timetrack:modal-content-loaded', initializePickers);
    initializePickers();

    // The session form is inserted into the dialog after its HTML is fetched.
    // Observe the dialog itself so initialization does not depend on script load order.
    const modalContent = document.querySelector('[data-session-modal-content]');
    if (modalContent && window.MutationObserver) {
        new MutationObserver(initializePickers).observe(modalContent, {childList: true, subtree: true});
    }

    if (!dialog || !labelForm) return;

    const nameField = labelForm.querySelector('[name="name"]');
    const errorBox = labelForm.querySelector('[data-label-form-errors]');

    document.addEventListener('click', event => {
        if (event.target.closest('[data-open-label-dialog]')) {
            if (!getLabelList()) return;
            errorBox.textContent = '';
            nameField.value = '';
            dialog.showModal();
            nameField.focus();
        }
        if (event.target.closest('[data-close-label-dialog]')) dialog.close();
        if (event.target === dialog) dialog.close();
    });

    labelForm.addEventListener('submit', async event => {
        event.preventDefault();
        errorBox.textContent = '';
        const submitButton = labelForm.querySelector('[type="submit"]');
        submitButton.disabled = true;
        try {
            const csrfToken = labelForm.querySelector('[name="csrfmiddlewaretoken"]')?.value;
            const response = await fetch(labelForm.action, {
                method: 'POST',
                body: new FormData(labelForm),
                credentials: 'same-origin',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    ...(csrfToken ? {'X-CSRFToken': csrfToken} : {}),
                },
            });
            const responseText = await response.text();
            let result;
            try {
                result = JSON.parse(responseText);
            } catch (error) {
                if (response.redirected) {
                    throw new Error('Sua sessão expirou. Atualize a página e tente novamente.');
                }
                throw new Error(`O servidor respondeu com erro (HTTP ${response.status}) ao criar a etiqueta.`);
            }
            if (!response.ok) {
                const messages = Object.values(result.errors || {}).flat().map(error => error.message);
                errorBox.textContent = messages.join(' ')
                    || `Não foi possível criar a etiqueta (HTTP ${response.status}). Confira os dados e tente novamente.`;
                return;
            }

            if (!result.id || !result.name) {
                throw new Error('O servidor não confirmou a criação da etiqueta.');
            }

            const labelList = getLabelList();
            if (!labelList) throw new Error('O formulário de sessão não está disponível.');
            const checkbox = document.createElement('input');
            const index = labelList.querySelectorAll('input[type="checkbox"]').length;
            checkbox.type = 'checkbox';
            checkbox.name = 'labels';
            checkbox.value = result.id;
            checkbox.id = `id_labels_${index}`;
            checkbox.checked = true;

            const label = document.createElement('label');
            label.htmlFor = checkbox.id;
            label.append(checkbox, document.createTextNode(` ${result.name}`));
            const item = document.createElement(['UL', 'OL'].includes(labelList.tagName) ? 'li' : 'div');
            item.append(label);
            labelList.append(item);
            const picker = labelList.closest('[data-label-picker]');
            const filter = picker?.querySelector('[data-label-filter]');
            if (filter) filter.value = '';
            picker?.updateLabelChoices?.();
            dialog.close();
        } catch (error) {
            errorBox.textContent = error.message || 'Não foi possível criar a etiqueta. Verifique sua conexão e tente novamente.';
        } finally {
            submitButton.disabled = false;
        }
    });
})();
