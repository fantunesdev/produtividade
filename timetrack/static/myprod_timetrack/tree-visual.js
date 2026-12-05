(() => {
    const visual = document.querySelector('[data-tree-visual]');
    const svg = visual?.querySelector('[data-tree-connectors]');
    if (!visual || !svg) return;

    const draw = () => {
        const root = visual.querySelector('.tt-tree-root-list');
        if (!root) return;
        const bounds = visual.getBoundingClientRect();
        const rootBounds = root.getBoundingClientRect();
        const width = Math.max(visual.clientWidth, rootBounds.right - bounds.left + visual.scrollLeft + 12);
        const height = Math.max(visual.clientHeight, rootBounds.bottom - bounds.top + visual.scrollTop + 12);
        svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
        svg.setAttribute('width', width);
        svg.setAttribute('height', height);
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
    document.fonts?.ready.then(draw);

    let drag = null;
    let suppressClick = false;
    visual.addEventListener('pointerdown', event => {
        if (event.button !== 0) return;
        drag = {
            pointerId: event.pointerId,
            x: event.clientX,
            y: event.clientY,
            scrollLeft: visual.scrollLeft,
            scrollTop: visual.scrollTop,
            moved: false,
        };
        visual.setPointerCapture(event.pointerId);
    });
    visual.addEventListener('pointermove', event => {
        if (!drag || event.pointerId !== drag.pointerId) return;
        const deltaX = event.clientX - drag.x;
        const deltaY = event.clientY - drag.y;
        if (Math.abs(deltaX) > 3 || Math.abs(deltaY) > 3) {
            drag.moved = true;
            visual.classList.add('is-dragging');
            event.preventDefault();
        }
        if (drag.moved) {
            visual.scrollLeft = drag.scrollLeft - deltaX;
            visual.scrollTop = drag.scrollTop - deltaY;
        }
    });
    const stopDrag = event => {
        if (!drag || (event.pointerId !== undefined && event.pointerId !== drag.pointerId)) return;
        if (drag.moved) {
            suppressClick = true;
            window.setTimeout(() => { suppressClick = false; }, 0);
        }
        if (visual.hasPointerCapture(drag.pointerId)) visual.releasePointerCapture(drag.pointerId);
        drag = null;
        visual.classList.remove('is-dragging');
    };
    visual.addEventListener('pointerup', stopDrag);
    visual.addEventListener('pointercancel', stopDrag);
    visual.addEventListener('lostpointercapture', stopDrag);
    visual.addEventListener('click', event => {
        if (suppressClick) {
            event.preventDefault();
            event.stopPropagation();
        }
    }, true);
})();
