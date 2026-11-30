(() => {
    const columns = document.getElementById('board-columns');
    if (!columns) return;
    let draggedCard = null;

    columns.addEventListener('dragstart', event => {
        const card = event.target.closest('.board-card');
        if (!card) return;
        draggedCard = card;
        card.classList.add('is-dragging');
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData('text/plain', card.dataset.cardId);
    });

    columns.addEventListener('dragend', () => {
        if (draggedCard) draggedCard.classList.remove('is-dragging');
        draggedCard = null;
        columns.querySelectorAll('.card-stack').forEach(stack => stack.classList.remove('is-drop-target'));
    });

    columns.addEventListener('dragover', event => {
        const stack = event.target.closest('.card-stack');
        if (!stack || !draggedCard) return;
        event.preventDefault();
        stack.classList.add('is-drop-target');
        const after = [...stack.querySelectorAll('.board-card:not(.is-dragging)')]
            .find(card => event.clientY <= card.getBoundingClientRect().top + card.offsetHeight / 2);
        stack.insertBefore(draggedCard, after || null);
    });

    columns.addEventListener('dragleave', event => {
        const stack = event.target.closest('.card-stack');
        if (stack && !stack.contains(event.relatedTarget)) stack.classList.remove('is-drop-target');
    });

    columns.addEventListener('drop', async event => {
        const stack = event.target.closest('.card-stack');
        if (!stack || !draggedCard) return;
        event.preventDefault();
        stack.classList.remove('is-drop-target');
        const cards = [...stack.querySelectorAll('.board-card')];
        const form = draggedCard.querySelector('.move-card-token');
        const csrf = form.querySelector('[name=csrfmiddlewaretoken]').value;
        const payload = new URLSearchParams({list_id: stack.dataset.listId, position: cards.indexOf(draggedCard)});
        try {
            const response = await fetch(`/quadros/cartoes/${draggedCard.dataset.cardId}/mover/`, {
                method: 'POST',
                headers: {'X-CSRFToken': csrf, 'Content-Type': 'application/x-www-form-urlencoded'},
                body: payload,
            });
            if (!response.ok) window.location.reload();
        } catch (_) {
            window.location.reload();
        }
    });
})();
