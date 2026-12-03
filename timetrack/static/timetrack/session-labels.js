(() => {
    const dialog = document.getElementById('new-label-dialog');
    const labelForm = document.querySelector('[data-quick-label-form]');
    if (!dialog || !labelForm) return;

    const getLabelList = () => document.querySelector('.tt-label-field [id="id_labels"]');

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
            const item = document.createElement('li');
            item.append(label);
            labelList.append(item);
            dialog.close();
        } catch (error) {
            errorBox.textContent = error.message || 'Não foi possível criar a etiqueta. Verifique sua conexão e tente novamente.';
        } finally {
            submitButton.disabled = false;
        }
    });
})();
