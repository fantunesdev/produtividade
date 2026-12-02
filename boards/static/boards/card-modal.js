(() => {
    const dialog = document.getElementById('card-modal');
    if (!dialog) return;
    const content = dialog.querySelector('.card-modal-content');

    const loadCard = async url => {
        const response = await fetch(url, {headers: {'X-Requested-With': 'XMLHttpRequest'}});
        if (!response.ok) {
            const responseBody = await response.text();
            console.error('Card detail request failed', {
                url,
                status: response.status,
                response: responseBody,
            });
            throw new Error(`Não foi possível abrir o cartão (HTTP ${response.status}).`);
        }
        const html = await response.text();
        const documentFromResponse = new DOMParser().parseFromString(html, 'text/html');
        const card = documentFromResponse.querySelector('.card-detail');
        if (!card) throw new Error('A resposta não contém os detalhes do cartão.');
        content.replaceChildren(card);
        if (window.applyBoardLabelContrast) window.applyBoardLabelContrast(card);
        if (!dialog.open) dialog.showModal();
        dialog.scrollTop = 0;
    };

    document.addEventListener('click', event => {
        const link = event.target.closest('a.card-modal-open');
        if (!link) return;
        event.preventDefault();
        loadCard(link.href).catch(error => {
            content.textContent = error.message;
            if (!dialog.open) dialog.showModal();
        });
    });

    document.addEventListener('click', event => {
        if (event.target === dialog) dialog.close();
    });

    document.addEventListener('submit', async event => {
        const form = event.target.closest('#card-modal form');
        if (!form || event.defaultPrevented) return;
        event.preventDefault();
        const submitButtons = [...form.querySelectorAll('button[type="submit"], input[type="submit"]')];
        submitButtons.forEach(button => { button.disabled = true; });
        try {
            const response = await fetch(form.action || window.location.href, {
                method: (form.method || 'POST').toUpperCase(),
                body: new FormData(form),
                headers: {'X-Requested-With': 'XMLHttpRequest'},
            });
            if (!response.ok) throw new Error('Não foi possível salvar a alteração.');
            const html = await response.text();
            const documentFromResponse = new DOMParser().parseFromString(html, 'text/html');
            const card = documentFromResponse.querySelector('.card-detail');
            if (!card) {
                dialog.close();
                window.location.reload();
                return;
            }
            content.replaceChildren(card);
            if (window.applyBoardLabelContrast) window.applyBoardLabelContrast(card);
        } catch (error) {
            window.alert(error.message);
            submitButtons.forEach(button => { button.disabled = false; });
        }
    });

    if (dialog.dataset.autoOpenUrl) {
        loadCard(dialog.dataset.autoOpenUrl).catch(error => {
            content.textContent = error.message;
            dialog.showModal();
        });
    }
})();
