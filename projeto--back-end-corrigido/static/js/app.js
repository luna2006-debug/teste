const TOKEN_KEY = 'pinkmercado_token';
const USER_KEY = 'pinkmercado_user';

let carrinho = [];
let estadoBusca = {
    modo: 'produtos', // 'produtos' ou 'users'
    termo: '',
    page: 1,
    limit: 12,
    totalResults: 0
};

const IMAGENS_PRODUTOS = {
    1: 'https://www.gulfdeals.com/cdn/shop/files/Untitled_design_6_9987fbbd-94e3-4bcf-92a0-4b7de067cc66_1024x.png?v=1730895436',
    2: 'https://www.oficinadanet.com.br/imagens/obj_item/1909/dell-i3520wadl1010bts.jpg',
    3: 'https://gbarbosa.vtexassets.com/arquivos/ids/234920/655cac5f3ccb107f03c54b3c.jpg?v=638361690589730000',
    4: 'https://a-static.mlcdn.com.br/w/600/h/600/monitor-ultrawide-lg-29wl500-b-29-full-hd-ips-led-hdmi-freesync/magazineluiza/232283500/5a00c42906f8f9b8ba4d00672f84a4ba.jpg',
    5: 'https://redragon.com/cdn/shop/files/RedragonK671104-KeyMechanicalGamingKeyboard.png?v=1751281460&width=1000',
    6: 'https://resource.logitechg.com/content/dam/gaming/en/products/refreshed-g203/2025-update/g203-mouse-3qtr-high-back-angle-black-gallery-7.png',
    7: 'https://welaxhome.com/cdn/shop/files/lc5bz_6.webp?v=1779161627&width=1920',
    8: 'https://mobileimages.lowes.com/productimages/39a55d5f-53f8-4baa-b117-6ef697c99e2e/86368398.jpeg?size=pdhz',
    9: 'https://uk.hyperx.com/cdn/shop/files/hyperx_cloud_ii_red_1_main.jpg?v=1770037214',
    10: 'https://down-ph.img.susercontent.com/file/3ee9ab5bb45460480d8599b2748f3804',
    11: 'https://img.ep-cdn.com/i/500/500/xw/xwrjgqmetzubodcfphik/kingston-1tb-m-2-nvme-snv2s-1000g-ssd-nv2-series-ssd-hard-disk-cene.jpg'
};

document.addEventListener('DOMContentLoaded', () => {
    atualizarEstadoAuthUI();
    configurarModais();
    configurarEventos();
    carregarProdutos('', 1);
});

function obterToken() {
    return localStorage.getItem(TOKEN_KEY);
}

function obterUsuarioLogado() {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    try {
        return JSON.parse(raw);
    } catch {
        return null;
    }
}

function atualizarEstadoAuthUI() {
    const token = obterToken();
    const user = obterUsuarioLogado();
    const loggedOutEl = document.getElementById('authLoggedOut');
    const loggedInEl = document.getElementById('authLoggedIn');
    const greetingEl = document.getElementById('userGreeting');

    if (token && user) {
        loggedOutEl.classList.add('hidden');
        loggedInEl.classList.remove('hidden');
        greetingEl.textContent = `Olá, ${user.nome}`;
    } else {
        loggedOutEl.classList.remove('hidden');
        loggedInEl.classList.add('hidden');
        greetingEl.textContent = '';
    }
}

function abrirModal(modalId) {
    const el = document.getElementById(modalId);
    if (el) el.classList.remove('hidden');
}

function fecharModal(modalId) {
    const el = document.getElementById(modalId);
    if (el) el.classList.add('hidden');
}

function definirFeedback(elementId, mensagem, sucesso = false) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = mensagem;
    el.classList.toggle('success', sucesso);
}

function extrairMensagemErro(data, fallback) {
    if (!data || typeof data !== 'object') return fallback;
    if (data.error) return data.error;
    if (data.msg) return data.msg;
    if (data.validation_error && Array.isArray(data.validation_error.body_params)) {
        const msgs = data.validation_error.body_params
            .map(err => `${(err.loc || []).join('.')}: ${err.msg}`)
            .filter(Boolean);
        if (msgs.length > 0) return msgs.join(' | ');
    }
    return fallback;
}

function configurarModais() {
    document.querySelectorAll('[data-close]').forEach(btn => {
        btn.addEventListener('click', () => {
            fecharModal(btn.getAttribute('data-close'));
        });
    });

    document.querySelectorAll('.modal-backdrop').forEach(backdrop => {
        backdrop.addEventListener('click', (evento) => {
            if (evento.target === backdrop) {
                backdrop.classList.add('hidden');
            }
        });
    });
}

function configurarEventos() {
    document.getElementById('logoHome')?.addEventListener('click', () => {
        const searchInput = document.getElementById('searchInput');
        if (searchInput) searchInput.value = '';
        carregarProdutos('', 1);
    });

    document.getElementById('btnOpenLogin')?.addEventListener('click', () => {
        definirFeedback('loginMessage', '');
        abrirModal('loginModal');
    });

    document.getElementById('btnOpenRegister')?.addEventListener('click', () => {
        definirFeedback('registerMessage', '');
        abrirModal('registerModal');
    });

    document.getElementById('btnOpenProduct')?.addEventListener('click', () => {
        definirFeedback('productMessage', '');
        abrirModal('productModal');
    });

    document.getElementById('btnLogout')?.addEventListener('click', () => {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
        atualizarEstadoAuthUI();
    });

    document.getElementById('cartButton')?.addEventListener('click', () => {
        renderizarCarrinho();
        abrirModal('cartModal');
    });

    document.getElementById('btnClearCart')?.addEventListener('click', () => {
        carrinho = [];
        atualizarContadorCarrinho();
        renderizarCarrinho();
    });

    document.getElementById('searchForm')?.addEventListener('submit', (evento) => {
        evento.preventDefault();
        const termoBruto = (document.getElementById('searchInput')?.value || '').trim();
        if (termoBruto.startsWith('@')) {
            const termoUsuario = termoBruto.slice(1).trim();
            buscarERenderizarUsuarios(termoUsuario, 1);
        } else {
            carregarProdutos(termoBruto, 1);
        }
    });

    document.getElementById('btnPrevPage')?.addEventListener('click', () => {
        if (estadoBusca.page <= 1) return;
        const novaPagina = estadoBusca.page - 1;
        if (estadoBusca.modo === 'users') {
            buscarERenderizarUsuarios(estadoBusca.termo, novaPagina);
        } else {
            carregarProdutos(estadoBusca.termo, novaPagina);
        }
    });

    document.getElementById('btnNextPage')?.addEventListener('click', () => {
        if (estadoBusca.totalResults < estadoBusca.limit) return;
        const novaPagina = estadoBusca.page + 1;
        if (estadoBusca.modo === 'users') {
            buscarERenderizarUsuarios(estadoBusca.termo, novaPagina);
        } else {
            carregarProdutos(estadoBusca.termo, novaPagina);
        }
    });

    document.getElementById('loginForm')?.addEventListener('submit', tratarLogin);
    document.getElementById('registerForm')?.addEventListener('submit', tratarCadastro);
    document.getElementById('productForm')?.addEventListener('submit', tratarNovoProduto);
}

async function tratarLogin(evento) {
    evento.preventDefault();
    definirFeedback('loginMessage', 'Entrando...');

    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value;

    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await response.json();

        if (!response.ok) {
            definirFeedback('loginMessage', extrairMensagemErro(data, 'Falha no login.'));
            return;
        }

        localStorage.setItem(TOKEN_KEY, data.token);
        localStorage.setItem(USER_KEY, JSON.stringify(data.user));
        atualizarEstadoAuthUI();
        evento.target.reset();
        fecharModal('loginModal');
    } catch (erro) {
        console.error('Erro no login:', erro);
        definirFeedback('loginMessage', 'Erro de conexão com o servidor.');
    }
}

async function tratarCadastro(evento) {
    evento.preventDefault();
    definirFeedback('registerMessage', 'Cadastrando...');

    const nome = document.getElementById('registerNome').value.trim();
    const email = document.getElementById('registerEmail').value.trim();
    const password = document.getElementById('registerPassword').value;

    try {
        const response = await fetch('/users', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nome, email, password })
        });
        const data = await response.json();

        if (!response.ok) {
            definirFeedback('registerMessage', extrairMensagemErro(data, 'Não foi possível cadastrar.'));
            return;
        }

        definirFeedback('registerMessage', 'Conta criada! Faça login para continuar.', true);
        evento.target.reset();
        setTimeout(() => {
            fecharModal('registerModal');
            document.getElementById('loginEmail').value = email;
            abrirModal('loginModal');
        }, 900);
    } catch (erro) {
        console.error('Erro no cadastro:', erro);
        definirFeedback('registerMessage', 'Erro de conexão com o servidor.');
    }
}

async function tratarNovoProduto(evento) {
    evento.preventDefault();
    const token = obterToken();
    if (!token) {
        definirFeedback('productMessage', 'Faça login para cadastrar produtos.');
        return;
    }

    definirFeedback('productMessage', 'Salvando produto...');

    const payload = {
        nome: document.getElementById('productNome').value.trim(),
        preco: Number(document.getElementById('productPreco').value),
        avaliacao: Number(document.getElementById('productAvaliacao').value),
        categoria: document.getElementById('productCategoria').value.trim()
    };

    try {
        const response = await fetch('/produtos', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(payload)
        });
        const data = await response.json();

        if (response.status === 401) {
            localStorage.removeItem(TOKEN_KEY);
            localStorage.removeItem(USER_KEY);
            atualizarEstadoAuthUI();
            definirFeedback('productMessage', 'Sessão expirada. Faça login novamente.');
            return;
        }

        if (!response.ok) {
            definirFeedback('productMessage', extrairMensagemErro(data, 'Erro ao cadastrar produto.'));
            return;
        }

        evento.target.reset();
        document.getElementById('productAvaliacao').value = '5';
        fecharModal('productModal');
        await carregarProdutos('', 1);
    } catch (erro) {
        console.error('Erro ao cadastrar produto:', erro);
        definirFeedback('productMessage', 'Erro de conexão com o servidor.');
    }
}

function atualizarPaginacaoUI(titulo) {
    const titleEl = document.getElementById('sectionTitle');
    const pageInfoEl = document.getElementById('pageInfo');
    const prevBtn = document.getElementById('btnPrevPage');
    const nextBtn = document.getElementById('btnNextPage');

    if (titleEl) titleEl.textContent = titulo;
    if (pageInfoEl) pageInfoEl.textContent = `Página ${estadoBusca.page}`;
    if (prevBtn) prevBtn.disabled = estadoBusca.page <= 1;
    if (nextBtn) nextBtn.disabled = estadoBusca.totalResults < estadoBusca.limit;
}

async function carregarProdutos(termo = '', page = 1) {
    const grid = document.getElementById('productGrid');
    if (!grid) return;

    const limit = 12;
    const params = new URLSearchParams({
        termo,
        page: String(page),
        limit: String(limit)
    });

    try {
        const response = await fetch(`/produtos?${params.toString()}`);
        if (!response.ok) throw new Error('Erro ao buscar produtos');

        const data = await response.json();
        const produtos = Array.isArray(data.results) ? data.results : [];

        estadoBusca = {
            modo: 'produtos',
            termo,
            page: data.page || page,
            limit: data.limit || limit,
            totalResults: produtos.length
        };

        atualizarPaginacaoUI(
            termo ? `Resultados para "${termo}"` : 'Destaques para você'
        );

        grid.replaceChildren();
        if (produtos.length === 0) {
            const vazio = document.createElement('p');
            vazio.className = 'empty-note';
            vazio.textContent = 'Nenhum produto encontrado.';
            grid.appendChild(vazio);
            return;
        }

        produtos.forEach(produto => {
            grid.appendChild(criarCardProduto(produto));
        });
    } catch (erro) {
        console.error('Erro ao carregar produtos:', erro);
        grid.textContent = 'Não foi possível carregar os produtos.';
    }
}

async function buscarERenderizarUsuarios(termoUsuario = '', page = 1) {
    const grid = document.getElementById('productGrid');
    if (!grid) return;

    const limit = 8;
    const params = new URLSearchParams({
        termo: termoUsuario,
        page: String(page),
        limit: String(limit)
    });

    try {
        const response = await fetch(`/users?${params.toString()}`);
        if (!response.ok) throw new Error('Erro ao buscar usuários');

        const data = await response.json();
        const users = Array.isArray(data.results) ? data.results : [];

        estadoBusca = {
            modo: 'users',
            termo: termoUsuario,
            page: data.page || page,
            limit: data.limit || limit,
            totalResults: users.length
        };

        atualizarPaginacaoUI(
            termoUsuario ? `Vendedores: @${termoUsuario}` : 'Todos os vendedores'
        );

        grid.replaceChildren();
        if (users.length === 0) {
            const vazio = document.createElement('p');
            vazio.className = 'empty-note';
            vazio.textContent = 'Nenhum usuário encontrado.';
            grid.appendChild(vazio);
            return;
        }

        users.forEach(user => {
            const userCard = document.createElement('div');
            userCard.className = 'product-card user-card';

            const titulo = document.createElement('div');
            titulo.className = 'title';
            titulo.textContent = `@${user.nome}`;

            const resumo = document.createElement('p');
            resumo.className = 'seller';
            const qtd = Array.isArray(user.produtos) ? user.produtos.length : 0;
            resumo.textContent = `${qtd} produto(s) cadastrado(s)`;

            userCard.append(titulo, resumo);
            grid.appendChild(userCard);

            (user.produtos || []).forEach(produto => {
                grid.appendChild(criarCardProduto({ ...produto, user_nome: user.nome }));
            });
        });
    } catch (erro) {
        console.error('Erro ao buscar usuários:', erro);
        grid.textContent = 'Não foi possível exibir os usuários.';
    }
}

function criarCardProduto(produto) {
    const card = document.createElement('div');
    card.className = 'product-card';

    const img = document.createElement('img');
    img.src = IMAGENS_PRODUTOS[produto.id] || (
        'https://placehold.co/300x200/ffb6d9/ffffff?text=' +
        encodeURIComponent(produto.nome || 'Produto')
    );
    img.alt = produto.nome || 'Produto';

    const meta = document.createElement('div');
    meta.className = 'meta';

    const categoriaBadge = document.createElement('span');
    categoriaBadge.className = 'badge';
    categoriaBadge.textContent = produto.categoria || 'Geral';

    const nota = document.createElement('span');
    const estrelas = Math.max(0, Math.min(5, Number(produto.avaliacao) || 0));
    nota.textContent = estrelas > 0 ? `${'★'.repeat(estrelas)} (${estrelas})` : 'Sem nota';

    meta.append(categoriaBadge, nota);

    const title = document.createElement('div');
    title.className = 'title';
    title.textContent = produto.nome;

    const seller = document.createElement('div');
    seller.className = 'seller';
    seller.textContent = produto.user_nome ? `Vendedor: @${produto.user_nome}` : 'Vendedor: PinkMercado';

    const price = document.createElement('div');
    price.className = 'price';
    price.textContent = Number(produto.preco).toLocaleString('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    });

    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Adicionar ao Carrinho';
    button.addEventListener('click', () => adicionarAoCarrinho(produto));

    card.append(img, meta, title, seller, price, button);
    return card;
}

function adicionarAoCarrinho(produto) {
    carrinho.push({
        id: produto.id,
        nome: produto.nome,
        preco: Number(produto.preco) || 0
    });
    atualizarContadorCarrinho();
}

function atualizarContadorCarrinho() {
    const countEl = document.getElementById('cartCount');
    if (countEl) countEl.textContent = String(carrinho.length);
}

function renderizarCarrinho() {
    const listEl = document.getElementById('cartList');
    const emptyEl = document.getElementById('cartEmpty');
    const totalEl = document.getElementById('cartTotal');
    if (!listEl || !emptyEl || !totalEl) return;

    listEl.replaceChildren();
    emptyEl.classList.toggle('hidden', carrinho.length > 0);

    let soma = 0;
    carrinho.forEach((item, index) => {
        soma += item.preco;

        const li = document.createElement('li');
        li.className = 'cart-item';

        const texto = document.createElement('span');
        texto.textContent = `${item.nome} — ${item.preco.toLocaleString('pt-BR', {
            style: 'currency',
            currency: 'BRL'
        })}`;

        const btnRemover = document.createElement('button');
        btnRemover.type = 'button';
        btnRemover.className = 'btn-secondary';
        btnRemover.textContent = 'Remover';
        btnRemover.addEventListener('click', () => {
            carrinho.splice(index, 1);
            atualizarContadorCarrinho();
            renderizarCarrinho();
        });

        li.append(texto, btnRemover);
        listEl.appendChild(li);
    });

    totalEl.textContent = `Total: ${soma.toLocaleString('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    })}`;
}
