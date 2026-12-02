(() => {
    window.applyBoardLabelContrast = root => {
        root.querySelectorAll('.card-label-chip, .label-choice-color, .board-label-chip').forEach(label => {
            const rgb = getComputedStyle(label).backgroundColor.match(/[\d.]+/g);
            if (!rgb || rgb.length < 3) return;
            const [red, green, blue] = rgb.slice(0, 3).map(Number);
            const brightness = (red * 299 + green * 587 + blue * 114) / 1000;
            label.classList.toggle('is-dark-label', brightness > 155);
        });
    };

    window.applyBoardLabelContrast(document);
})();
