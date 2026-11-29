const modal = document.querySelector('#atividade-semelhante-modal');
const container = document.querySelector('#atividade-semelhante-formulario');
const status = document.querySelector('#atividade-semelhante-status');
let carregamento;
let salvando = false;

function destruirEditor() {
    const editor = window.CKEDITOR?.instances.id_detalhamento;
    if (editor) editor.destroy();
}

function renderizarFormulario(html) {
    destruirEditor();
    container.innerHTML = html;
    const textarea = container.querySelector('[data-type="ckeditortype"]');
    if (textarea && window.CKEDITOR) {
        CKEDITOR.replace(textarea.id, {
            ...JSON.parse(textarea.dataset.config),
            width: '100%',
        });
    }
    container.querySelector('#id_data')?.focus();
}

function verificarResposta(response) {
    if (!response.ok || response.redirected) {
        throw new Error('Não foi possível completar a operação. Verifique sua sessão e tente novamente.');
    }
}

document.querySelectorAll('.atividade-semelhante-button').forEach(button => {
    button.addEventListener('click', async () => {
        carregamento = new AbortController();
        const signal = carregamento.signal;
        status.textContent = 'Carregando formulário…';
        container.replaceChildren();
        modal.showModal();
        try {
            const response = await fetch(button.dataset.url, {signal});
            verificarResposta(response);
            const html = await response.text();
            if (signal.aborted) return;
            renderizarFormulario(html);
            status.textContent = '';
        } catch (error) {
            if (error.name !== 'AbortError') status.textContent = error.message;
        }
    });
});

document.querySelector('#fechar-semelhante').addEventListener('click', () => {
    if (!salvando) modal.close();
});
container.addEventListener('click', event => {
    if (event.target.id === 'cancelar-semelhante' && !salvando) modal.close();
});
modal.addEventListener('cancel', event => {
    if (salvando) event.preventDefault();
});
modal.addEventListener('close', () => {
    carregamento?.abort();
    destruirEditor();
    container.replaceChildren();
    status.textContent = '';
});

container.addEventListener('submit', async event => {
    event.preventDefault();
    if (salvando) return;
    const form = event.target;
    window.CKEDITOR?.instances.id_detalhamento?.updateElement();
    const dados = new FormData(form);
    salvando = true;
    form.querySelectorAll('button').forEach(button => button.disabled = true);
    status.textContent = 'Salvando atividade…';
    try {
        const response = await fetch(form.action, {method: 'POST', body: dados});
        verificarResposta(response);
        if (response.headers.get('Content-Type')?.includes('application/json')) {
            const resultado = await response.json();
            if (!resultado.salva) throw new Error('Não foi possível salvar a atividade.');
            window.location.reload();
        } else {
            renderizarFormulario(await response.text());
            status.textContent = 'Confira os campos indicados.';
        }
    } catch (error) {
        status.textContent = error.message;
    } finally {
        salvando = false;
        container.querySelectorAll('button').forEach(button => button.disabled = false);
    }
});

container.addEventListener('change', async event => {
    if (event.target.id !== 'id_area') return;
    const area = event.target.value;
    const dependentes = ['subarea', 'plataforma', 'pessoa'];
    const selects = dependentes.map(campo => container.querySelector(`#id_${campo}`));
    selects.forEach(select => {
        select.replaceChildren(new Option('---------', ''));
        select.disabled = Boolean(area);
    });
    if (!area) return;
    try {
        const listas = await Promise.all(dependentes.map(async campo => {
            const response = await fetch(`/api/areas/${area}/${campo}s/`);
            verificarResposta(response);
            return response.json();
        }));
        if (container.querySelector('#id_area')?.value !== area) return;
        listas.forEach((lista, index) => {
            lista.forEach(item => selects[index].add(new Option(item.nome, item.id)));
        });
        status.textContent = '';
    } catch (error) {
        status.textContent = error.message;
    } finally {
        if (container.querySelector('#id_area')?.value === area) {
            selects.forEach(select => select.disabled = false);
        }
    }
});
