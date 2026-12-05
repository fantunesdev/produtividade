document.addEventListener('DOMContentLoaded', () => {
    const labelsNode = document.getElementById('label-chart-names');
    const hoursNode = document.getElementById('label-chart-hours');
    const chartCanvas = document.getElementById('label-hours-chart');
    let chart = null;
    const formatHoursTick = value => {
        const totalMinutes = Math.round(Number(value) * 60);
        const hours = Math.floor(totalMinutes / 60);
        const minutes = totalMinutes % 60;
        if (!hours) return `${minutes}m`;
        return minutes ? `${hours}h ${minutes}m` : `${hours}h`;
    };

    if (labelsNode && hoursNode && chartCanvas && window.Chart) {
        const labels = JSON.parse(labelsNode.textContent);
        const hours = JSON.parse(hoursNode.textContent);
        chart = new Chart(chartCanvas.getContext('2d'), {
            type: 'bar',
            data: {
                labels,
                datasets: [{
                    label: 'Horas',
                    data: hours,
                    backgroundColor: 'rgba(139, 0, 0, 0.78)',
                    borderColor: 'rgba(139, 0, 0, 1)',
                    borderWidth: 1,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                legend: { display: false },
                scales: {
                    yAxes: [{
                        ticks: {
                            beginAtZero: true,
                            stepSize: 0.25,
                            callback: value => formatHoursTick(value),
                        },
                        scaleLabel: { display: true, labelString: 'Tempo investido' },
                    }],
                },
                tooltips: {
                    callbacks: {
                        label: tooltipItem => formatHoursTick(tooltipItem.yLabel),
                    },
                },
            },
        });
    }

    const formatDuration = seconds => {
        const whole = Math.max(0, Math.floor(seconds));
        const hours = Math.floor(whole / 3600);
        const minutes = Math.floor((whole % 3600) / 60);
        return hours ? `${hours}h ${String(minutes).padStart(2, '0')}m` : `${minutes}m`;
    };

    const runningRows = Array.from(document.querySelectorAll('[data-live-entry]'));
    const runningClocks = Array.from(document.querySelectorAll('[data-running-clock]'));
    if (!runningRows.length && !runningClocks.length) return;

    const startedAt = Date.parse((runningRows[0] || runningClocks[0]).dataset.startedAt);
    const baseSeconds = Number((runningRows[0] || runningClocks[0]).dataset.baseSeconds || 0);
    const renderedSeconds = Number(runningRows[0]?.dataset.renderedSeconds || baseSeconds);
    const sessionIsInSelectedWeek = runningRows.length > 0;
    const totalNode = document.querySelector('[data-live-total]');
    const initialTotal = totalNode ? Number(totalNode.dataset.seconds) : 0;
    const labelNodes = Array.from(document.querySelectorAll('[data-group-total]'));
    const initialLabels = new Map(labelNodes.map(node => [node.dataset.groupId, Number(node.dataset.seconds)]));
    const row = runningRows[0];
    const grouping = document.querySelector('.tt-page')?.dataset.grouping || 'labels';
    const groupIds = row ? (row.closest('tr').dataset[grouping === 'concepts' ? 'conceptIds' : 'labelIds'] || '').split(',').filter(Boolean) : [];

    const update = () => {
        const elapsed = Math.max(0, Math.floor((Date.now() - startedAt) / 1000));
        const currentSeconds = baseSeconds + elapsed;
        const delta = currentSeconds - renderedSeconds;
        runningRows.forEach(node => { node.textContent = formatDuration(currentSeconds); });
        runningClocks.forEach(node => { node.textContent = formatDuration(currentSeconds); });
        if (sessionIsInSelectedWeek && totalNode) {
            totalNode.textContent = formatDuration(initialTotal + delta);
            totalNode.dataset.seconds = String(initialTotal + delta);
        }
        labelNodes.forEach((node, index) => {
            if (!sessionIsInSelectedWeek) return;
            if (!groupIds.includes(node.dataset.groupId)) return;
            const seconds = (initialLabels.get(node.dataset.groupId) || 0) + delta;
            node.dataset.seconds = String(seconds);
            node.textContent = formatDuration(seconds);
            if (chart && chart.data.datasets[0]) chart.data.datasets[0].data[index] = seconds / 3600;
        });
        if (chart) chart.update(0);
    };

    update();
    window.setInterval(update, 1000);
});
