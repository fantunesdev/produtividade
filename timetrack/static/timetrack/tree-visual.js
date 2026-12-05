(() => {
    const visual = document.querySelector('[data-tree-visual]');
    const svg = visual?.querySelector('[data-tree-connectors]');
    if (!visual || !svg) return;

    const draw = () => {
        const bounds = visual.getBoundingClientRect();
        const width = Math.max(1, visual.scrollWidth);
        const height = Math.max(1, visual.scrollHeight);
        svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
        svg.replaceChildren();

        visual.querySelectorAll('li').forEach(parentItem => {
            const childList = Array.from(parentItem.children).find(child => child.tagName === 'UL');
            if (!childList) return;
            const parent = Array.from(parentItem.children).find(child => child.matches('[data-tree-node]'));
            const children = Array.from(childList.children)
                .map(item => Array.from(item.children).find(child => child.matches('[data-tree-node]')))
                .filter(Boolean);
            if (!parent || !children.length) return;

            const parentRect = parent.getBoundingClientRect();
            const childRects = children.map(node => node.getBoundingClientRect());
            const startX = parentRect.left - bounds.left + visual.scrollLeft + parentRect.width / 2;
            const startY = parentRect.bottom - bounds.top + visual.scrollTop;
            const endY = Math.min(...childRects.map(rect => rect.top - bounds.top + visual.scrollTop));
            const childXs = childRects.map(rect => rect.left - bounds.left + visual.scrollLeft + rect.width / 2);
            const midY = startY + Math.max(14, (endY - startY) / 2);

            const addPath = pathData => {
                const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                path.setAttribute('d', pathData);
                path.setAttribute('class', 'tt-tree-connector');
                svg.append(path);
            };
            addPath(`M ${startX} ${startY} V ${midY}`);
            if (childXs.length > 1) addPath(`M ${Math.min(...childXs)} ${midY} H ${Math.max(...childXs)}`);
            childXs.forEach(childX => addPath(`M ${childX} ${midY} V ${endY}`));
        });
    };

    draw();
    window.addEventListener('resize', draw);
    visual.addEventListener('scroll', draw, {passive: true});
    if (window.ResizeObserver) {
        const observer = new ResizeObserver(draw);
        observer.observe(visual);
        visual.querySelectorAll('[data-tree-node]').forEach(node => observer.observe(node));
    }
})();
