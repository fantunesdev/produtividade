(() => {
    const dialog = document.getElementById('new-label-dialog');
    const form = dialog?.querySelector('[data-quick-label-form]');
    const errorBox = form?.querySelector('[data-label-form-errors]');
    const nameField = form?.querySelector('[name="name"]');
    const relationForm = document.querySelector('[data-tree-relation-form]');
    if (!dialog || !form || !errorBox || !nameField || !relationForm) return;

    document.addEventListener('click', event => {
        if (event.target.closest('[data-open-tree-label-dialog]')) {
            errorBox.textContent = '';
            nameField.value = '';
            dialog.showModal();
            nameField.focus();
        }
        if (event.target.closest('[data-close-label-dialog]') || event.target === dialog) dialog.close();
    });

    form.addEventListener('submit', async event => {
        event.preventDefault();
        errorBox.textContent = '';
        const submit = form.querySelector('[type="submit"]');
        submit.disabled = true;
        try {
            const csrf = form.querySelector('[name="csrfmiddlewaretoken"]')?.value;
            const response = await fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                credentials: 'same-origin',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    ...(csrf ? {'X-CSRFToken': csrf} : {}),
                },
            });
            const result = await response.json();
            if (!response.ok) {
                errorBox.textContent = Object.values(result.errors || {}).flat()
                    .map(error => error.message).join(' ') || 'Não foi possível criar a etiqueta.';
                return;
            }
            const selects = Array.from(relationForm.querySelectorAll('select[name="source_label"], select[name="related_label"]'));
            selects.forEach(select => {
                if (select.querySelector(`option[value="${result.id}"]`)) return;
                const option = new Option(result.name, result.id);
                select.add(option);
            });
            dialog.close();
            selects[0]?.focus();
        } catch (error) {
            errorBox.textContent = error.message || 'Não foi possível criar a etiqueta.';
        } finally {
            submit.disabled = false;
        }
    });
})();
