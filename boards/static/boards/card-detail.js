(() => {
    let draggedItem = null;

    const applyFormatting = button => {
        const editor = button.closest('[data-text-editor]');
        const textarea = editor && editor.querySelector('textarea');
        if (!textarea) return;

        const command = button.dataset.format;
        let start = textarea.selectionStart;
        let end = textarea.selectionEnd;
        let value = textarea.value;
        let selectionStart = start;
        let selectionEnd = end;

        if (command === 'bullet' || command === 'number') {
            const lineStart = value.lastIndexOf('\n', Math.max(0, start - 1)) + 1;
            const nextLineBreak = value.indexOf('\n', end);
            const lineEnd = nextLineBreak === -1 ? value.length : nextLineBreak;
            const selectedLines = value.slice(lineStart, lineEnd).split('\n');
            const marker = command === 'bullet' ? '- ' : '1. ';
            const formatted = selectedLines.map(line => line.trim() ? `${marker}${line}` : line).join('\n');
            textarea.setRangeText(formatted, lineStart, lineEnd, 'select');
            selectionStart = lineStart;
            selectionEnd = lineStart + formatted.length;
        } else if (command === 'link') {
            const selectedText = value.slice(start, end) || 'texto do link';
            let url = window.prompt('Endereço do link (URL):', 'https://');
            if (!url) return;
            url = url.trim();
            if (!/^https?:\/\//i.test(url)) url = `https://${url}`;
            const replacement = `[${selectedText}](${url})`;
            textarea.setRangeText(replacement, start, end, 'select');
            selectionStart = start + selectedText.length + 3;
            selectionEnd = selectionStart + url.length;
        } else {
            const formats = {
                bold: ['**', '**', 'texto em negrito'],
                italic: ['*', '*', 'texto em itálico'],
                strike: ['~~', '~~', 'texto tachado'],
            };
            const [before, after, placeholder] = formats[command];
            const selectedText = value.slice(start, end) || placeholder;
            const replacement = `${before}${selectedText}${after}`;
            textarea.setRangeText(replacement, start, end, 'select');
            selectionStart = start + before.length;
            selectionEnd = selectionStart + selectedText.length;
        }

        textarea.focus();
        textarea.setSelectionRange(selectionStart, selectionEnd);
        textarea.dispatchEvent(new Event('input', {bubbles: true}));
    };

    document.addEventListener('click', event => {
        document.querySelectorAll('.card-detail details[open]').forEach(popover => {
            if (!popover.contains(event.target)) popover.open = false;
        });

        const labelEditToggle = event.target.closest('.label-edit-toggle');
        if (labelEditToggle) {
            const form = labelEditToggle.closest('.label-option').querySelector('.label-edit-form');
            form.classList.toggle('is-hidden');
            return;
        }

        const createLabelToggle = event.target.closest('.label-create-toggle');
        if (createLabelToggle) {
            const form = createLabelToggle.closest('.label-popover').querySelector('.label-create-form');
            form.classList.toggle('is-hidden');
            if (!form.classList.contains('is-hidden')) form.querySelector('input[name="name"]').focus();
            return;
        }

        const colorSwatch = event.target.closest('.label-color-swatch');
        if (colorSwatch) {
            const form = colorSwatch.closest('form');
            form.querySelector('input[name="color"]').value = colorSwatch.dataset.labelColor;
            const customColor = form.querySelector('.label-custom-color');
            if (customColor) customColor.value = colorSwatch.dataset.labelColor;
            form.querySelectorAll('.label-color-swatch').forEach(swatch => swatch.classList.toggle('is-active', swatch === colorSwatch));
            return;
        }

        const formatButton = event.target.closest('[data-format]');
        if (formatButton) {
            applyFormatting(formatButton);
            return;
        }

        const inlineDisplay = event.target.closest('[data-inline-edit]');
        if (inlineDisplay) {
            const field = inlineDisplay.closest('.card-inline-field');
            inlineDisplay.classList.add('is-hidden');
            const form = field.querySelector('.card-inline-form');
            form.classList.remove('is-hidden');
            form.querySelector('input, textarea').focus();
            return;
        }

        const inlineCancel = event.target.closest('[data-inline-cancel]');
        if (inlineCancel) {
            const field = inlineCancel.closest('.card-inline-field');
            field.querySelector('.card-inline-form').classList.add('is-hidden');
            field.querySelector('[data-inline-edit]').classList.remove('is-hidden');
            return;
        }

        const dueDateBadge = event.target.closest('[data-open-due-editor]');
        if (dueDateBadge) {
            const editor = document.querySelector('[data-due-editor]');
            if (editor) {
                editor.open = true;
                const dateInput = editor.querySelector('input[type="date"]');
                if (dateInput) dateInput.focus();
            }
            return;
        }

        const feedView = event.target.closest('[data-feed-view]');
        if (feedView) {
            const panel = feedView.closest('.card-activity-panel');
            const view = feedView.dataset.feedView;
            panel.querySelectorAll('[data-feed-view]').forEach(button => {
                button.setAttribute('aria-pressed', String(button === feedView));
            });
            panel.querySelectorAll('[data-feed-kind]').forEach(entry => {
                entry.hidden = view !== 'both' && entry.dataset.feedKind !== view;
            });
            return;
        }

        const commentEdit = event.target.closest('[data-comment-edit]');
        if (commentEdit) {
            const entry = commentEdit.closest('.card-feed-comment');
            entry.querySelector('.comment-edit-form').classList.remove('is-hidden');
            entry.querySelector('.card-comment-actions').classList.add('is-hidden');
            entry.querySelector('.comment-edit-form textarea').focus();
            return;
        }

        const commentCancel = event.target.closest('[data-comment-cancel]');
        if (commentCancel) {
            const entry = commentCancel.closest('.card-feed-comment');
            entry.querySelector('.comment-edit-form').classList.add('is-hidden');
            entry.querySelector('.card-comment-actions').classList.remove('is-hidden');
            return;
        }

        const titleButton = event.target.closest('.checklist-title-button');
        if (titleButton) {
            const checklist = titleButton.closest('.card-checklist');
            checklist.querySelector('.checklist-title-form').classList.remove('is-hidden');
            titleButton.classList.add('is-hidden');
            checklist.querySelector('.checklist-title-form input[name="title"]').focus();
            return;
        }

        const itemButton = event.target.closest('.checklist-item-text');
        if (itemButton) {
            const item = itemButton.closest('.checklist-item');
            item.querySelector('.checklist-item-editor').classList.remove('is-hidden');
            itemButton.classList.add('is-hidden');
            item.querySelector('.checklist-item-editor input[name="text"]').focus();
            return;
        }

        const cancelButton = event.target.closest('.checklist-cancel-edit');
        if (cancelButton) {
            const checklist = cancelButton.closest('.card-checklist');
            checklist.querySelectorAll('.checklist-title-form, .checklist-item-editor').forEach(form => form.classList.add('is-hidden'));
            checklist.querySelectorAll('.checklist-title-button, .checklist-item-text').forEach(button => button.classList.remove('is-hidden'));
        }
    });

    document.addEventListener('keydown', event => {
        const editableDisplay = event.target.closest('[data-inline-edit][role="button"]');
        if (editableDisplay && (event.key === 'Enter' || event.key === ' ')) {
            event.preventDefault();
            editableDisplay.click();
        }
    });

    document.addEventListener('input', event => {
        if (event.target.matches('.label-search')) {
            const query = event.target.value.trim().toLocaleLowerCase();
            event.target.closest('.label-popover').querySelectorAll('.label-option').forEach(option => {
                option.hidden = !option.dataset.labelName.includes(query);
            });
        }
        if (event.target.matches('.label-custom-color')) {
            const form = event.target.closest('form');
            form.querySelector('input[name="color"]').value = event.target.value.toUpperCase();
            form.querySelectorAll('.label-color-swatch').forEach(swatch => swatch.classList.remove('is-active'));
        }
    });

    if (window.applyBoardLabelContrast) window.applyBoardLabelContrast(document);

    document.addEventListener('dragstart', event => {
        const item = event.target.closest('.checklist-item');
        if (!item) return;
        draggedItem = item;
        item.classList.add('is-dragging');
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData('text/plain', item.dataset.itemId);
    });

    document.addEventListener('dragend', () => {
        if (draggedItem) draggedItem.classList.remove('is-dragging');
        draggedItem = null;
        document.querySelectorAll('.checklist-items').forEach(list => list.classList.remove('is-drop-target'));
    });

    document.addEventListener('dragover', event => {
        const list = event.target.closest('.checklist-items');
        if (!list || !draggedItem) return;
        event.preventDefault();
        list.classList.add('is-drop-target');
        const after = [...list.querySelectorAll('.checklist-item:not(.is-dragging)')]
            .find(item => event.clientY <= item.getBoundingClientRect().top + item.offsetHeight / 2);
        list.insertBefore(draggedItem, after || null);
    });

    document.addEventListener('dragleave', event => {
        const list = event.target.closest('.checklist-items');
        if (list && !list.contains(event.relatedTarget)) list.classList.remove('is-drop-target');
    });

    document.addEventListener('drop', async event => {
        const list = event.target.closest('.checklist-items');
        if (!list || !draggedItem) return;
        event.preventDefault();
        list.classList.remove('is-drop-target');
        const items = [...list.querySelectorAll('.checklist-item')];
        const csrf = draggedItem.querySelector('[name="csrfmiddlewaretoken"]').value;
        const moveUrl = document.getElementById('card-checklists').dataset.moveTemplate
            .replace('/0/mover/', `/${draggedItem.dataset.itemId}/mover/`);
        const payload = new URLSearchParams({checklist_id: list.dataset.checklistId, position: items.indexOf(draggedItem)});
        try {
            const response = await fetch(moveUrl, {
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
