const cancelar = document.querySelector('#cancelar-semelhante');
if (cancelar) {
    cancelar.addEventListener('click', () => {
        window.parent.postMessage('atividade-semelhante-cancelada', window.location.origin);
    });
}
if (document.querySelector('#atividade-semelhante-salva')) {
    window.parent.postMessage('atividade-semelhante-salva', window.location.origin);
}
document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        window.parent.postMessage('atividade-semelhante-cancelada', window.location.origin);
    }
});
