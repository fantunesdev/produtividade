(() => {
    const dialog = document.getElementById('session-modal');
    const content = dialog?.querySelector('[data-session-modal-content]');
    const status = dialog?.querySelector('[data-session-modal-status]');
    const title = dialog?.querySelector('#session-modal-title');
    if (!dialog || !content || !status || !title) return;

    let requestController;
    let saving = false;

    const closeDialog = () => {
        if (!saving) dialog.close();
    };

    document.addEventListener('click', async event => {
        const deleteButton = event.target.closest('[data-session-delete-url]');
        if (deleteButton) {
            if (!window.confirm('Excluir esta sessão? Esta ação não pode ser desfeita.')) return;
            const form = deleteButton.closest('form');
            const csrfToken = form?.querySelector('[name="csrfmiddlewaretoken"]')?.value;
            deleteButton.disabled = true;
            status.textContent = 'Excluindo sessão…';
            try {
                const response = await fetch(deleteButton.dataset.sessionDeleteUrl, {
                    method: 'POST',
                    credentials: 'same-origin',
                    body: form ? new FormData(form) : undefined,
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        ...(csrfToken ? {'X-CSRFToken': csrfToken} : {}),
                    },
                });
                const result = await response.json();
                if (!response.ok || !result.deleted) throw new Error('Não foi possível excluir a sessão.');
                window.location.reload();
            } catch (error) {
                status.textContent = error.message;
                deleteButton.disabled = false;
            }
            return;
        }

        const button = event.target.closest('[data-modal-url], [data-session-modal-url]');
        if (button) {
            requestController?.abort();
            requestController = new AbortController();
            content.replaceChildren();
            status.textContent = 'Carregando…';
            title.textContent = button.dataset.modalTitle || button.dataset.sessionModalTitle || 'Nova sessão';
            dialog.showModal();
            try {
                const url = button.dataset.modalUrl || button.dataset.sessionModalUrl;
                const response = await fetch(url, {
                    signal: requestController.signal,
                    headers: {'X-Requested-With': 'XMLHttpRequest'},
                });
                if (!response.ok || response.redirected) throw new Error('Não foi possível carregar a sessão.');
                content.innerHTML = await response.text();
                window.dispatchEvent(new Event('timetrack:modal-content-loaded'));
                status.textContent = '';
                content.querySelector('[autofocus], [name="duration_minutes"], [name="content"]')?.focus();
            } catch (error) {
                if (error.name !== 'AbortError') status.textContent = error.message;
            }
            return;
        }
        if (event.target.closest('[data-close-session-modal]')) closeDialog();
        if (event.target === dialog) closeDialog();
    });

    dialog.addEventListener('cancel', event => {
        if (saving) event.preventDefault();
    });
    dialog.addEventListener('close', () => {
        requestController?.abort();
        content.replaceChildren();
        status.textContent = '';
    });

    content.addEventListener('submit', async event => {
        const form = event.target.closest('[data-modal-form]');
        if (!form) return;
        event.preventDefault();
        if (saving) return;

        saving = true;
        status.textContent = 'Salvando…';
        form.querySelectorAll('button').forEach(button => { button.disabled = true; });
        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                headers: {'X-Requested-With': 'XMLHttpRequest'},
            });
            if (!response.ok) throw new Error('Não foi possível salvar a sessão.');
            if (response.headers.get('Content-Type')?.includes('application/json')) {
                const result = await response.json();
                if (!result.saved) throw new Error('Não foi possível salvar a sessão.');
                window.location.reload();
                return;
            }
            content.innerHTML = await response.text();
            window.dispatchEvent(new Event('timetrack:modal-content-loaded'));
            status.textContent = 'Confira os campos indicados.';
        } catch (error) {
            status.textContent = error.message;
        } finally {
            saving = false;
            content.querySelectorAll('button').forEach(button => { button.disabled = false; });
        }
    });
})();
