const modalSemelhante = document.querySelector('#atividade-semelhante-modal');
const frameSemelhante = document.querySelector('#atividade-semelhante-frame');

document.querySelectorAll('.atividade-semelhante-button').forEach(button => {
    button.addEventListener('click', () => {
        frameSemelhante.src = button.dataset.url;
        modalSemelhante.showModal();
    });
});
document.querySelector('#fechar-semelhante').addEventListener('click', () => modalSemelhante.close());
modalSemelhante.addEventListener('close', () => frameSemelhante.removeAttribute('src'));
window.addEventListener('message', event => {
    if (event.origin !== window.location.origin || event.source !== frameSemelhante.contentWindow) {
        return;
    }
    if (event.data === 'atividade-semelhante-salva') {
        modalSemelhante.close();
        window.location.reload();
    } else if (event.data === 'atividade-semelhante-cancelada') {
        modalSemelhante.close();
    }
});
