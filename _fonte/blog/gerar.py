"""Gera o blog do ohtopico (páginas estáticas no visual da janela de navegador).

Uso:
    python gerar.py --site CAMINHO_DO_SITE --imagens PASTA [PASTA ...] [--slides PASTA] [--ate AAAA-MM-DD] [--sitemap]

- Cada post de posts.json vira site/blog/<slug>/index.html, com o texto de conteudo/<slug>.html.
- site/blog/index.html mostra os 5 posts publicados mais novos (data <= --ate; sem --ate, todos);
  os anteriores ficam em site/blog/pagina/N/ e cada categoria em site/blog/categoria/<slug>/ (5 por página).
- site/mentoria/index.html sai com noindex enquanto tiver trechos [pendentes].
- site/formacao-continuada/index.html é a página de serviço da formação continuada em IA.
- site/prompts-para-professores/index.html é a biblioteca de prompts no visual da série pra Prof (prompts.json +
  conteudo/biblioteca-prompts.html + prompts-pra-prof.css/.js, sobre o estilo de ia-pra-prof/index.html).
- site/quiz-pensamento-computacional/index.html é o quiz de pensamento computacional (quiz.json + conteudo/quiz-pensamento-computacional.html),
  com uma página por nível em resultado/<nível>/ (noindex) para o LinkedIn mostrar a imagem do nível.
- site/teste-proficiencia-informatica/index.html é o teste de proficiência em informática (teste-informatica.json +
  conteudo/teste-proficiencia-informatica.html); usa o quiz.css do quiz e o próprio assets/teste.js.
- site/computacao-na-escola/index.html é o guia de implantação de Computação na escola (conteudo/computacao-na-escola.html).
- site/lei-do-celular-nas-escolas/index.html é o guia da Lei 15.100/2025 para professores (conteudo/lei-do-celular-nas-escolas.html).
- site/matematica-adaptada/index.html é o repositório de matemática adaptada (conteudo/matematica-adaptada.html + os cartões de
  _fonte/matematica-adaptada/indice.json; as fichas em si são geradas por _fonte/matematica-adaptada/gerar.py).
- site/assistencia-por-voz/index.html apresenta o projeto de assistência por voz (teste-mestrado), com os avisos de privacidade.
- --sitemap atualiza o bloco do blog dentro de site/sitemap.xml (entre os marcadores).
- Posts com data depois de --ate não saem no site: a pasta, a imagem e os slides deles são apagados
  do site, se já existirem. Assim a automação diária (.github/workflows/publicar-blog.yml) libera
  cada post no dia certo.
- Rodar duas vezes com os mesmos arquivos gera exatamente o mesmo resultado (sem commits à toa).
"""
import argparse
import hashlib
import html
import json
import math
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho',
         'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
AUTORA = {
    '@type': 'Person',
    '@id': 'https://ohtopico.com.br/#julia',
    'name': 'Júlia Roberta Quoos Alves',
    'alternateName': ['Júlia Quoos', 'Júlia Roberta Quoos', 'Quoos'],
    'url': 'https://ohtopico.com.br/',
}
FONTES = ('\n'
          '\n'
          '<link rel="stylesheet" href="/assets/fontes/fontes.css">')
# Tema salvo do site e aviso de que a página está dentro da janela "Busca"
SCRIPT_TOPO = ("<script>try { const t = JSON.parse(localStorage.getItem('iapraprof:theme')); if (t) document.documentElement.dataset.theme = t; } catch (e) {}\n"
               "if (window.self !== window.top) document.documentElement.classList.add('emoldurado');</script>")
# Versão dos arquivos de estilo e script: muda só quando o conteúdo deles muda
VERSAO_CSS = hashlib.md5((AQUI / 'blog.css').read_bytes() + (AQUI / 'blog.js').read_bytes()).hexdigest()[:10]
# o assistente (chatbot de busca) fica em /assistente/ na raiz do site; o índice é gerado por _fonte/assistente/indexar.py
_ASSISTENTE = AQUI.parent.parent / 'assistente'
VERSAO_ASSISTENTE = hashlib.md5(b''.join((_ASSISTENTE / n).read_bytes() for n in ('assistente.js', 'assistente.css') if (_ASSISTENTE / n).exists())).hexdigest()[:10]

esc = html.escape
# Largura das miniaturas da grade do blog (o dobro do tamanho na tela, para ficar nítida em telas de alta densidade)
MINI_LARGURA = 480


def data_extenso(d):
    a, m, dia = map(int, d.split('-'))
    return f'{dia} de {MESES[m - 1]} de {a}'


def minutos_leitura(corpo):
    palavras = len(re.sub(r'<[^>]+>', ' ', corpo).split())
    return max(1, math.ceil(palavras / 200))


def json_ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2) + '\n</script>'


def cabeca(titulo, descricao, url, imagem, imagem_alt, tipo_og, extra='', robots='index, follow'):
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(descricao)}">
<meta name="author" content="Júlia Roberta Quoos Alves">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{tipo_og}">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="Júlia Quoos">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(descricao)}">
<meta property="og:image" content="{imagem}">
<meta property="og:image:alt" content="{esc(imagem_alt)}">
<meta name="twitter:card" content="summary_large_image">
{extra}
{SCRIPT_TOPO}
{FONTES}
<link rel="stylesheet" href="/assets/fontawesome/css/all.min.css">
<link rel="stylesheet" href="/blog/assets/blog.css?v={VERSAO_CSS}">
<link rel="alternate" type="application/rss+xml" title="Blog de Júlia Roberta Quoos Alves" href="/blog/feed.xml">
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-Z7QDTBLC4K"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());

  gtag('config', 'G-Z7QDTBLC4K');
</script>
</head>'''


CONTEXTO = {'posts': [], 'contador': None, 'agendados': []}

MENU_INICIAR = [
    ('Profissional', [
        ('fa-regular fa-file-lines', 'Leia-me', '/#abrir=win-leiame'),
        ('fa-regular fa-id-card', 'Currículo', '/curriculo/'),
        ('fa-solid fa-magnifying-glass', 'Busca no site', '/#abrir=win-navegador'),
        ('fa-solid fa-book-open', 'IA pra Prof', '/ia-pra-prof/'),
        ('fa-solid fa-toolbox', 'Tech pra Prof', '/tech-pra-prof/'),
        ('fa-solid fa-shapes', 'Material didático', '/material-didatico/'),
        ('fa-solid fa-hands-holding-child', 'Material adaptado', '/material-adaptado/'),
        ('fa-solid fa-puzzle-piece', 'Matemática adaptada', '/matematica-adaptada/'),
        ('fa-regular fa-newspaper', 'Blog', '/blog/'),
        ('fa-solid fa-chalkboard-user', 'Formação e mentoria', '/formacao-e-mentoria/'),
        ('fa-regular fa-clipboard', 'Biblioteca de prompts', '/prompts-para-professores/'),
        ('fa-solid fa-list-check', 'Quiz de pensamento computacional', '/quiz-pensamento-computacional/'),
        ('fa-solid fa-laptop', 'Teste de informática', '/teste-proficiencia-informatica/'),
    ]),
    ('Diversão', [
        ('fa-regular fa-star', 'Atualizações', '/#abrir=win-diario'),
        ('fa-solid fa-diagram-project', 'Interesses', '/#abrir=win-nuvem'),
        ('fa-regular fa-face-smile', 'Mascote', '/#abrir=win-pet'),
        ('fa-solid fa-music', 'Player', '/#abrir=win-player'),
        ('fa-regular fa-moon', 'Tarot', '/#abrir=win-tarot'),
        ('fa-solid fa-paintbrush', 'Paint', '/#abrir=win-paint'),
        ('fa-regular fa-heart', 'Paciência', '/#abrir=win-paciencia'),
    ]),
]


def slug_secao(s):
    s = unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def menu_iniciar():
    partes = []
    for i, (titulo, itens) in enumerate(MENU_INICIAR):
        if i:
            partes.append('<hr class="menu-sep">')
        partes.append(f'<p class="menu-heading">{titulo}</p>')
        for icone, nome, href in itens:
            externo = ' target="_blank" rel="noopener"' if href.startswith('http') else ''
            partes.append(f'<a class="menu-item" href="{href}"{externo}><i class="{icone}" aria-hidden="true"></i> {nome}</a>')
    return '\n    '.join(partes)


def laterais(atual):
    posts = CONTEXTO['posts']
    secoes = []
    for p in posts:
        if p['secao'] not in secoes:
            secoes.append(p['secao'])
    recentes = ''.join(f'<li><a href="/blog/{p["slug"]}/">{esc(p["titulo"])}</a></li>' for p in reversed(posts[-5:]))
    temas = ''.join(f'<li><a href="/blog/categoria/{slug_secao(s)}/">{esc(s)}</a></li>' for s in secoes)
    navegue = [('◄', 'Área de trabalho', '/', ''), ('⌂', 'Início do blog', '/blog/', 'blog'), ('✦', 'Formação e mentoria', '/formacao-e-mentoria/', 'ofertas'),
               ('▣', 'Para escolas e redes', '/para-escolas/', 'escolas'),
               ('❖', 'Biblioteca de prompts', '/prompts-para-professores/', 'prompts'),
               ('✱', 'Quiz de pensamento computacional', '/quiz-pensamento-computacional/', 'quiz'),
               ('▤', 'Teste de informática', '/teste-proficiencia-informatica/', 'teste'),
               ('☺', 'Currículo', '/curriculo/', '')]
    projetos = [('▲', 'Material didático', '/material-didatico/', ''),
                ('◆', 'Material adaptado', '/material-adaptado/', ''),
                ('✎', 'Guia IA pra Prof', '/ia-pra-prof/', ''),
                ('◇', 'Guia Tech pra Prof', '/tech-pra-prof/', ''),
                ('▦', 'Computação na escola', '/computacao-na-escola/', 'computacao'),
                ('▮', 'Lei do celular nas escolas', '/lei-do-celular-nas-escolas/', 'celular'),
                ('✚', 'Matemática adaptada', '/matematica-adaptada/', 'adaptada'),
                ('◉', 'Assistência por voz', '/assistencia-por-voz/', 'assistencia'),
                ('⬢', 'Mundo para professores', '/mundo/professores/', 'mundo')]
    atual_attr = ' aria-current="page"'

    def lista(itens):
        return ''.join(f'<li><a href="{h}"{atual_attr if c and c == atual else ""}><span aria-hidden="true">{ic}</span> {n}</a></li>'
                       for ic, n, h, c in itens)
    nav = lista(navegue)
    esquerda = f'''<aside class="lateral lateral-esq" aria-label="Menu do blog">
            <section class="caixa caixa-amarela">
                <h2 class="caixa-titulo">★ Navegue</h2>
                <ul class="lista-menu">{nav}</ul>
                <button type="button" class="btn98 tema-btn" id="tema-btn"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg> Tema claro/escuro</button>
            </section>
            <section class="caixa">
                <h2 class="caixa-titulo">★ Temas</h2>
                <ul class="lista-menu">{temas}</ul>
            </section>
            <section class="caixa caixa-verde">
                <h2 class="caixa-titulo">★ Posts recentes</h2>
                <ul class="lista-recentes">{recentes}</ul>
            </section>
        </aside>'''
    direita = f'''<aside class="lateral lateral-dir" aria-label="Projetos e sobre a autora">
            <nav class="caixa caixa-verde caixa-projetos" aria-label="Projetos">
                <h2 class="caixa-titulo">★ Projetos</h2>
                <ul class="lista-menu">{lista(projetos)}</ul>
            </nav>
            <section class="caixa">
                <h2 class="caixa-titulo">★ Quem escreve</h2>
                <img class="foto" src="/img/perfil.jpg" alt="Foto de Júlia Roberta Quoos Alves" width="96" height="96" loading="lazy">
                <p><strong>Júlia Roberta Quoos Alves</strong>, professora de computação no RS e formadora de professores em IA. Do código ao quadro.</p>
                <a class="btn98 escuro" href="/blog/quem-e-julia-quoos/">Minha história</a>
            </section>
            <section class="caixa caixa-amarela">
                <h2 class="caixa-titulo">★ Formação e mentoria</h2>
                <p>Mentoria individual para professores, a partir de R$ 200 a sessão, e formação para escolas e redes.</p>
                <a class="btn98 escuro" href="/formacao-e-mentoria/">Ver as opções</a>
            </section>
            <section class="caixa caixa-contador">
                <h2 class="caixa-titulo">★ Visitas</h2>
                <p class="contador"><span class="sr-only">Total de visitas: </span><span data-numero>------</span></p>
                <p class="miudo">Contador do GoatCounter, sem identificar quem visita. <a href="/privacidade/">Privacidade</a></p>
            </section>
            <section class="caixa">
                <h2 class="caixa-titulo">★ Selos</h2>
                <ul class="selos">
                    <li class="selo selo-amarelo">feito à mão</li>
                    <li class="selo selo-verde"><a href="/privacidade/">privacidade</a></li>
                    <li class="selo selo-vermelho">♥ professores</li>
                    <li class="selo"><a href="/blog/feed.xml">RSS</a></li>
                </ul>
            </section>
        </aside>'''
    return esquerda, direita


def moldura(arquivo, endereco, voltar, conteudo, status, atual):
    esquerda, direita = laterais(atual)
    ultimo = CONTEXTO['posts'][-1] if CONTEXTO['posts'] else None
    letreiro = ''
    if ultimo:
        letreiro = (f'<a href="/blog/{ultimo["slug"]}/">✦ Post novo: {esc(ultimo["titulo"])}</a>'
                    '<a href="/formacao-e-mentoria/">✦ Formação e mentoria para professores, escolas e redes</a>'
                    '<a href="/prompts-para-professores/">✦ Biblioteca de prompts para professores</a>'
                    '<a href="/quiz-pensamento-computacional/">✦ Quiz de pensamento computacional para professores</a>'
                    '<a href="/ia-pra-prof/">✦ Guia gratuito IA pra Prof</a>'
                    '<a href="/tech-pra-prof/">✦ Tech pra Prof: tecnologias para professores</a>')
    contador = ''
    if CONTEXTO['contador']:
        contador = (f'<script data-goatcounter="https://{CONTEXTO["contador"]}.goatcounter.com/count" '
                    'async src="//gc.zgo.at/count.js"></script>\n')

    return f'''<body data-contador="{CONTEXTO['contador'] or ''}">
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<div class="area">
<div class="janela">
    <header class="cabecalho">
        <a class="marca-site" href="/">Júlia Quoos</a>
        <nav class="cabecalho-links" aria-label="Principal">
            <a href="/blog/"{' aria-current="page"' if atual == 'blog' else ''}>Blog</a>
            <a href="/material-didatico/">Material didático</a>
            <a href="/mundo/">Mundo</a>
            <a href="/formacao-e-mentoria/"{' aria-current="page"' if atual in ('ofertas', 'mentoria', 'formacao', 'tecnologias') else ''}>Formação e mentoria</a>
        </nav>
    </header>
    <div class="corpo">
        <main class="pagina" id="conteudo" tabindex="-1">
{conteudo}
        </main>
        {esquerda}
        {direita}
    </div>
</div>
</div>
<footer class="rodape">
    <nav class="letreiro" aria-label="Destaques">{letreiro}</nav>
    <p>© 2026 Júlia Roberta Quoos Alves · professora de computação no Rio Grande do Sul</p>
    <p><a href="mailto:contato@ohtopico.com.br">contato@ohtopico.com.br</a> · <a href="https://www.linkedin.com/in/ohtopico" rel="me">LinkedIn</a> · <a href="https://www.facebook.com/profile.php?id=61596036681061" rel="me">Facebook</a> · <a href="https://www.instagram.com/ohtopico/" rel="me">Instagram</a> · <a href="https://github.com/ohtopico" rel="me">GitHub</a> · <a href="https://whatsapp.com/channel/0029VbE27754Y9ltvms5nG2g" rel="me">Canal no WhatsApp</a> · <a href="/apoie/">Apoie o projeto</a> · <a href="/blog/feed.xml">RSS</a> · <a href="/">Área de trabalho</a> · <a href="/privacidade/">Privacidade</a></p>
</footer>
{contador}<script src="/blog/assets/blog.js?v={VERSAO_CSS}" defer></script>
<script src="/assistente/assistente.js?v={VERSAO_ASSISTENTE}" defer></script>
</body>
</html>
'''


def seletor(rotulo, padrao, nome_padrao, opcoes):
    """Botões que escolhem uma seção da página (blog: categoria; biblioteca: disciplina).
    Sem JavaScript são links para as seções, e todo o conteúdo continua na página (indexável).
    Com JavaScript (blog.js), mostram só a seção escolhida; padrao é a opção marcada ao abrir
    ('todos' mostra todas as seções, dentro do elemento id="todos")."""
    botoes = ([('todos', nome_padrao)] if nome_padrao else []) + opcoes
    itens = ''.join(f'<li><a class="botao-secao" href="#{v}" data-secao="{v}">{esc(n)}</a></li>'
                    for v, n in botoes)
    return (f'<nav class="seletor" aria-label="{esc(rotulo)}" data-seletor data-padrao="{padrao}">'
            f'<ul>{itens}</ul></nav>')


def figura(post, img_dim):
    w, h = img_dim
    return (f'<figure class="infografico">\n'
            f'<img src="/blog/img/{post["imagem"]}" width="{w}" height="{h}" alt="{esc(post["alt"])}" loading="lazy" decoding="async">\n'
            f'<figcaption>{esc(post["legenda"])} <a href="/blog/img/{post["imagem"]}" download>Baixar imagem</a></figcaption>\n'
            f'</figure>')


def inserir_imagem(corpo, post, fig):
    marca = post['imagem_depois_de']
    if marca not in corpo:
        raise SystemExit(f'Marcador da imagem não encontrado em {post["slug"]}: {marca}')
    if post.get('imagem_antes'):
        return corpo.replace(marca, fig + '\n\n' + marca, 1)
    return corpo.replace(marca, marca + '\n\n' + fig, 1)


def caixa_slides(post, tamanhos):
    s = post['slides']
    kb = round(tamanhos[s['pdf']] / 1024)
    return (f'<section class="slides-baixar" aria-labelledby="slides-titulo">\n'
            f'<h2 id="slides-titulo">Slides para a aula</h2>\n'
            f'<p>{s["quantidade"]} slides em PDF (formato 16:9), nas cores do site, seguindo o roteiro do plano acima. É só projetar.</p>\n'
            f'<a class="btn98 baixar" href="/blog/slides/{s["pdf"]}" download type="application/pdf">'
            f'<i class="fa-solid fa-download" aria-hidden="true"></i> Baixar slides (PDF, {kb} KB)</a>\n'
            f'</section>')


def sem_links_agendados(corpo):
    """Tira o link (fica só o texto) para posts que ainda não saíram: o endereço deles dá 404 até a data."""
    for p in CONTEXTO['agendados']:
        corpo = re.sub(rf'<a [^>]*href="(?:https://ohtopico\.com\.br)?/blog/{re.escape(p["slug"])}/"[^>]*>(.*?)</a>',
                       r'\1', corpo, flags=re.S)
    return corpo


def pagina_post(cfg, post, ant, prox, dims, tamanhos=None):
    site = cfg['site']
    url = f'{site}/blog/{post["slug"]}/'
    img_url = f'{site}/blog/img/{post["imagem"]}'
    corpo = sem_links_agendados((AQUI / 'conteudo' / f'{post["slug"]}.html').read_text(encoding='utf-8').strip())
    corpo = inserir_imagem(corpo, post, figura(post, dims[post['imagem']]))
    # Infográficos extras do post: lista "imagens_extra" com imagem, alt, legenda e imagem_depois_de
    for extra in post.get('imagens_extra', []):
        corpo = inserir_imagem(corpo, extra, figura(extra, dims[extra['imagem']]))
    if post.get('slides'):
        if '<!-- slides -->' not in corpo:
            raise SystemExit(f'Marcador <!-- slides --> não encontrado em {post["slug"]}')
        corpo = corpo.replace('<!-- slides -->', caixa_slides(post, tamanhos), 1)
    minutos = minutos_leitura(corpo)
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'BlogPosting',
                '@id': url + '#post',
                'headline': post['titulo'],
                'description': post['descricao'],
                'url': url,
                'mainEntityOfPage': url,
                'image': {'@type': 'ImageObject', 'url': img_url, 'width': 1080, 'height': 1350},
                'datePublished': post['data'],
                'dateModified': post.get('atualizado', post['data']),
                'inLanguage': 'pt-BR',
                'keywords': post['palavras_chave'],
                'articleSection': post['secao'],
                'author': AUTORA,
                'publisher': {'@id': AUTORA['@id']},
                'isPartOf': {'@type': 'Blog', '@id': f'{site}/blog/#blog', 'name': 'Blog de Júlia Roberta Quoos Alves'},
                'timeRequired': f'PT{minutos}M',
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': f'{site}/blog/'},
                    {'@type': 'ListItem', 'position': 3, 'name': post['titulo'], 'item': url},
                ],
            },
        ],
    })
    extra = (f'<meta property="article:published_time" content="{post["data"]}">\n'
             f'<meta property="article:author" content="https://ohtopico.com.br/">\n'
             f'<meta property="article:section" content="{esc(post["secao"])}">\n'
             f'<meta property="og:image:width" content="1080">\n<meta property="og:image:height" content="1350">\n' + ld)
    # a assinatura só entra se o título continuar com até 60 caracteres (o Google corta o resto)
    titulo_pagina = post['titulo_seo'] if 'Quoos' in post['titulo_seo'] or len(post['titulo_seo']) > 46 else post['titulo_seo'] + ' | Júlia Quoos'
    head = cabeca(titulo_pagina, post['descricao'], url, img_url, post['alt'], 'article', extra)

    from urllib.parse import quote
    u = quote(url, safe='')
    t = quote(post['titulo'], safe='')
    vizinhos = ''
    if ant or prox:
        partes = []
        if ant:
            partes.append(f'<a class="ant" href="/blog/{ant["slug"]}/" rel="prev"><span>◄ Anterior</span>{esc(ant["titulo"])}</a>')
        if prox:
            partes.append(f'<a class="prox" href="/blog/{prox["slug"]}/" rel="next"><span>Próximo ►</span>{esc(prox["titulo"])}</a>')
        vizinhos = '<nav class="vizinhos" aria-label="Outros posts">' + ''.join(partes) + '</nav>'

    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li><a href="/blog/">Blog</a></li><li aria-current="page">{esc(post["secao"])}</li></ol></nav>
    <p class="rotulo">{esc(post["secao"])}</p>
    <h1>{esc(post["titulo"])}</h1>
    <p class="linha-fina">{esc(post["descricao"])}</p>
    <div class="meta">
        <img src="/img/perfil.jpg" alt="Foto de Júlia Roberta Quoos Alves" width="36" height="36">
        <span>Por <a href="/blog/quem-e-julia-quoos/" rel="author">Júlia Roberta Quoos Alves</a></span>
        <span><time datetime="{post["data"]}">{data_extenso(post["data"])}</time></span>
        <span>{minutos} min de leitura</span>
    </div>
    <div class="artigo">
{corpo}
    </div>
    <div class="compartilhar">
        <p>Compartilhar:</p>
        <a class="btn98" href="https://www.linkedin.com/sharing/share-offsite/?url={u}" target="_blank" rel="noopener">LinkedIn<span class="sr-only"> (abre em nova aba)</span></a>
        <a class="btn98" href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="noopener">Facebook<span class="sr-only"> (abre em nova aba)</span></a>
        <a class="btn98" href="https://wa.me/?text={t}%20{u}" target="_blank" rel="noopener">WhatsApp<span class="sr-only"> (abre em nova aba)</span></a>
    </div>
    <aside class="autora" aria-labelledby="sobre-autora">
        <img src="/img/perfil.jpg" alt="Foto de Júlia Roberta Quoos Alves" width="72" height="72" loading="lazy">
        <div>
            <h2 id="sobre-autora">Júlia Roberta Quoos Alves</h2>
            <p>Professora de computação no RS, mestranda em Ciência da Computação na UFSM e formadora de professores em inteligência artificial.</p>
            <p class="links"><a href="/mentoria/">Mentoria para professores</a> <a href="/ia-pra-prof/">Guia IA pra Prof</a> <a href="https://www.linkedin.com/in/ohtopico" rel="me">LinkedIn</a></p>
        </div>
    </aside>
    {vizinhos}
</article>'''
    status = f'Pronto · publicado em {data_extenso(post["data"])}'
    return head + '\n' + moldura(post['arquivo_janela'], f'ohtopico.com.br/blog/{post["slug"]}', '/blog/', conteudo, status, 'blog')


POR_PAGINA = 5


def secoes_do_blog(publicados):
    """Categorias na ordem do post mais recente de cada uma."""
    secoes = []
    for p in reversed(publicados):
        if p['secao'] not in secoes:
            secoes.append(p['secao'])
    return secoes


def url_lista(base, n):
    return base if n == 1 else f'{base}pagina/{n}/'


def paginas_indice(cfg, publicados):
    """Índice do blog em páginas de POR_PAGINA posts (mais novo primeiro):
    /blog/, /blog/pagina/2/, ... e uma lista por categoria em /blog/categoria/<slug>/ (também paginada).
    Devolve {caminho relativo a blog/: html}. Como o gerador roda a cada publicação agendada,
    as páginas acompanham sozinhas os posts que entram."""
    site = cfg['site']
    secoes = secoes_do_blog(publicados)
    novos = list(reversed(publicados))
    saida = {}

    def cartao(p):
        miniatura = Path(p['imagem']).stem + '-mini.webp'
        return f'''            <li class="previa">
                <a class="previa-img" href="/blog/{p["slug"]}/" tabindex="-1" aria-hidden="true">
                    <img src="/blog/img/{miniatura}" alt="Infográfico do post: {esc(p["legenda"])}" width="{MINI_LARGURA}" height="{round(MINI_LARGURA * 1.25)}" loading="lazy" decoding="async">
                </a>
                <div class="previa-texto">
                    <p class="previa-meta"><a href="/blog/categoria/{slug_secao(p["secao"])}/">{esc(p["secao"])}</a> · <time datetime="{p["data"]}">{data_extenso(p["data"])}</time></p>
                    <h2><a href="/blog/{p["slug"]}/">{esc(p["titulo"])}</a></h2>
                    <p class="previa-resumo">{esc(p["descricao"])}</p>
                    <a class="previa-ler" href="/blog/{p["slug"]}/">Ler o post<span class="sr-only"> {esc(p["titulo"])}</span> ›</a>
                </div>
            </li>'''

    def categorias(atual):
        itens = [('/blog/', 'Todos os posts', atual is None)] + \
                [(f'/blog/categoria/{slug_secao(s)}/', s, atual == s) for s in secoes]
        lis = ''.join(f'<li><a class="botao-secao" href="{u}"{" aria-current=\"page\"" if marcado else ""}>{esc(n)}</a></li>'
                      for u, n, marcado in itens)
        return f'<nav class="seletor categorias" aria-label="Categorias do blog"><ul>{lis}</ul></nav>'

    def paginacao(base, n, total):
        if total <= 1:
            return ''
        partes = []
        if n > 1:
            partes.append(f'<a class="btn98 pag-ant" href="{url_lista(base, n - 1)}" rel="prev">‹ Posts mais novos</a>')
        nums = ''.join(f'<li><a href="{url_lista(base, i)}"{" aria-current=\"page\"" if i == n else ""} aria-label="Página {i}">{i}</a></li>'
                       for i in range(1, total + 1))
        partes.append(f'<ol class="pag-numeros">{nums}</ol>')
        if n < total:
            partes.append(f'<a class="btn98 pag-prox" href="{url_lista(base, n + 1)}" rel="next">Posts anteriores ›</a>')
        return f'<nav class="paginacao" aria-label="Páginas do blog">{"".join(partes)}</nav>'

    def montar(lista, base, caminho_base, secao):
        total = max(1, math.ceil(len(lista) / POR_PAGINA))
        for n in range(1, total + 1):
            fatia = lista[(n - 1) * POR_PAGINA:n * POR_PAGINA]
            url = site + url_lista(base, n)
            sufixo = f', página {n}' if n > 1 else ''
            if secao:
                titulo_h1 = esc(secao)
                linha = f'Posts da categoria {esc(secao)}, do mais novo para o mais antigo.'
                titulo = f'{secao}: posts do blog da Júlia Quoos{sufixo}'
                descricao = f'Posts sobre {secao} no blog de Júlia Roberta Quoos Alves, professora de computação no Rio Grande do Sul.'
                rotulo = f'Blog · Categoria'
            else:
                titulo_h1 = 'Formação de professores em <span class="marca">IA</span>, na prática'
                linha = ('Textos curtos de Júlia Roberta Quoos Alves para professores, coordenadores e redes de ensino: '
                         'como começar a usar inteligência artificial com segurança, prompts prontos e Computação na BNCC.')
                titulo = f'Blog da Júlia Quoos{sufixo}: posts sobre IA e Computação' if n > 1 else 'Blog da Júlia Quoos: formação de professores em IA'
                descricao = 'Blog de Júlia Quoos sobre formação de professores em IA, prompts para planejar aulas, ética e LGPD na escola e Computação na BNCC.'
                rotulo = 'Blog'
            if n > 1:
                linha = f'Página {n} de {total}. ' + linha
                descricao = f'Página {n} de {total}. ' + descricao
            ld = json_ld({
                '@context': 'https://schema.org',
                '@type': 'CollectionPage' if (secao or n > 1) else 'Blog',
                '@id': url + ('#blog' if not secao and n == 1 else '#pagina'),
                'name': titulo,
                'description': descricao,
                'url': url,
                'inLanguage': 'pt-BR',
                'author': AUTORA,
                'publisher': {'@id': AUTORA['@id']},
                **({'isPartOf': {'@type': 'Blog', '@id': f'{site}/blog/#blog'}} if (secao or n > 1) else {}),
                'blogPost' if not secao and n == 1 else 'hasPart': [{
                    '@type': 'BlogPosting',
                    '@id': f'{site}/blog/{p["slug"]}/#post',
                    'headline': p['titulo'],
                    'url': f'{site}/blog/{p["slug"]}/',
                    'datePublished': p['data'],
                    'author': {'@id': AUTORA['@id']},
                } for p in fatia],
            })
            previas = '\n'.join(cartao(p) for p in fatia)
            vazio = '' if fatia else '        <p>Ainda não há posts publicados.</p>\n'
            chamada = '' if n > 1 or secao else '''
    <section class="chamada" aria-labelledby="chamada-mentoria">
        <h2 id="chamada-mentoria">Quer levar isso para a sua escola?</h2>
        <p>Faço mentoria individual, oficinas para equipes e <a href="/formacao-continuada/">formação continuada para escolas e redes de ensino</a>.</p>
        <a class="btn98" href="/mentoria/">Conhecer a mentoria</a>
    </section>'''
            titulo_lista = 'Últimos posts' if n == 1 and not secao else ('Posts' if n == 1 else f'Página {n}')
            conteudo = f'''<div class="texto capa">
    <p class="rotulo">{rotulo}</p>
    <h1>{titulo_h1}</h1>
    <p class="linha-fina">{linha}</p>
    <p class="seletor-titulo">Ver por categoria:</p>
{categorias(secao)}
    <section class="lista-posts" aria-labelledby="lista-titulo">
        <h2 class="tema-titulo" id="lista-titulo">{titulo_lista}</h2>
{vazio}        <ul class="previas">
{previas}
        </ul>
{paginacao(base, n, total)}
    </section>{chamada}
</div>'''
            img = f'{site}/blog/img/{fatia[0]["imagem"]}' if fatia else f'{site}/img/perfil.jpg'
            extra = ld
            if n > 1:
                extra = f'<link rel="prev" href="{site}{url_lista(base, n - 1)}">\n' + extra
            if n < total:
                extra = f'<link rel="next" href="{site}{url_lista(base, n + 1)}">\n' + extra
            head = cabeca(titulo, descricao, url, img, 'Infográfico do blog de Júlia Roberta Quoos Alves', 'website', extra)
            k = len(lista)
            endereco = 'ohtopico.com.br' + url_lista(base, n).rstrip('/')
            pagina = head + '\n' + moldura('blog.txt', endereco, '/blog/' if (secao or n > 1) else '/', conteudo,
                                           f'Pronto · {k} post{"s" if k != 1 else ""}', 'blog')
            saida[url_lista(caminho_base, n)] = pagina

    montar(novos, '/blog/', '', None)
    for s in secoes:
        montar([p for p in novos if p['secao'] == s], f'/blog/categoria/{slug_secao(s)}/', f'categoria/{slug_secao(s)}/', s)
    return saida


RETRATO = '/img/julia-quoos.jpg'


def quem_conduz():
    return f'''<section class="quem-conduz" aria-labelledby="quem-conduz">
        <img src="{RETRATO}" alt="Foto de Júlia Roberta Quoos Alves, de camisa listrada, sentada em um banco" width="800" height="1000" loading="lazy">
        <div>
            <h2 id="quem-conduz">Quem conduz</h2>
            <p><strong>Júlia Roberta Quoos Alves</strong>, professora de informática na educação básica, licenciada em Informática, bacharel em Ciência da Computação e mestranda em Ciência da Computação na UFSM. Trabalhou com engenharia de dados e pesquisa IA desde 2020.</p>
            <p>Do código ao quadro: o que eu levo para a formação é o que já testei com as minhas turmas.</p>
            <a class="btn98 escuro" href="/blog/quem-e-julia-quoos/">Minha história</a>
        </div>
    </section>'''


# Onde o trabalho já aconteceu: (título, resultado da avaliação ou '', fonte, link). Entra nas páginas de formação.
PROVAS = [
    ('Oficina "Fazendo as contas" para professores de matemática de Cerro Branco (RS)',
     'Formação na EMEF David Unfer, em 11/11/2026, com o programa A União Faz a Vida: trilhas da BNCC do 1º ao 9º ano, '
     'dinâmicas com problemas reais e o Escape da Matemática resolvido em grupo no telão.',
     'Publicação da Prefeitura de Cerro Branco, 12/11/2026',
     'https://www.facebook.com/photo?fbid=1563243955829801&set=a.452002483620626',
     [],
     ('/img/oficina-fazendo-as-contas-cerro-branco.jpg',
      'Professoras de matemática de Cerro Branco reunidas diante da tela com o título da oficina Fazendo as contas',
      1000, 750)),
    ('Formação de professores da rede municipal de Lagoão (RS)',
     'Na avaliação da oficina de matemática, os 6 professores que responderam consideraram os materiais adequados '
     'e o impacto na prática pedagógica excelente (3) ou bom (3).',
     'Publicação da Secretaria Municipal de Educação, Cultura e Desporto de Lagoão',
     'https://www.facebook.com/smecd.lagoao.9/posts/pfbid02bAHEq765qwf9dj8LqUtbNi1F6bYb7iNqCGyvjhDnz5cfor9rWH8ThRK2r1HHoRXVl'),
    ('Material adaptado de Matemática e Computação divulgado pela Prefeitura de Novo Cabrais (RS)',
     'A notícia apresenta as fichas adaptadas do 1º ao 9º ano, as versões em braille e o glossário em Libras, '
     'todos gratuitos para as escolas.',
     'Notícia da Prefeitura Municipal de Novo Cabrais, 10/11/2026',
     'https://www.novocabrais.rs.gov.br/noticia/3435/professora-cabraisense-desenvolve-material-didatico-de-computacao-e-matematica-para-escolas/',
     [('Portal Cabrais, 11/11/2026', 'https://portalcabrais.com.br/professora-cabraisense-desenvolve-material-didatico-inedito-de-computacao-e-matematica/')]),
    ('Pesquisa sobre a educação em Novo Cabrais (RS) no jornal O Correio',
     'A matéria apresenta minha análise dos dados do Censo Escolar e do IBGE de 2010 a 2022: escolas, matrículas, professores e o que melhorou no município.',
     'Matéria do jornal O Correio, de Cachoeira do Sul, 11/11/2026',
     'https://ocorreio.com.br/pesquisa-analisa-desempenho-de-novo-cabrais-nos-ultimos-anos/'),
    ('O Mundo do site em destaque no Computacional e no Computação na Escola',
     'A nota apresenta o Mundo como um ambiente em que os estudantes percorrem vilas, cumprem missões e exploram '
     'programação, circuitos e pixel art, com ferramentas para o professor acompanhar a turma.',
     'Computacional: Educação em Computação, 16/11/2026',
     'https://www.computacional.com.br/',
     [('Computação na Escola no Facebook', 'https://www.facebook.com/computacaoescola/posts/pfbid02RcUx9uRTgEQ8HSpRqeEi5X9aHyD6ZK7NH6d57ZtwtU2WcbNhYTC4BHJcD2uZ8xMql')],
     ('/img/mencao-computacional-mundo.jpg',
      'Capa do portal Computacional em 16/11/2026, com a nota sobre o Mundo do site em Últimas Notícias',
      1000, 314)),
    ('Artigo "Da habilidade à aula" publicado na SBC Horizontes',
     'O texto, na seção Educação do portal da Sociedade Brasileira de Computação, apresenta o material didático aberto: '
     'organizado pela habilidade da BNCC, pensado para funcionar sem laboratório e com orientação para docentes de outras áreas.',
     'SBC Horizontes, 06/12/2026',
     'https://horizontes.sbc.org.br/index.php/2026/12/da-habilidade-a-aula/'),
]


def secao_provas():
    if not PROVAS:
        return ''
    # Cada prova: (título, descrição, fonte, link) e, opcional, uma lista de (fonte, link) de outros
    # veículos que publicaram a mesma notícia e uma foto (src, alt, largura, altura)
    def item(t, d, f, u, extras=(), foto=None):
        links = ' · '.join(f'<a href="{esc(eu)}" target="_blank" rel="noopener">{esc(ef)}</a>'
                           for ef, eu in [(f, u), *extras])
        img = (f'<img class="prova-foto" src="{esc(foto[0])}" alt="{esc(foto[1])}" width="{foto[2]}" '
               f'height="{foto[3]}" loading="lazy">' if foto else '')
        return f'''            <li><strong>{esc(t)}</strong>{f'<br>{esc(d)}' if d else ''}<br>{links}{img}</li>'''
    itens = '\n'.join(item(*p) for p in PROVAS)
    return f'''<section class="provas" aria-labelledby="onde-aconteceu">
        <h2 id="onde-aconteceu">Onde o trabalho já aconteceu</h2>
        <ul>
{itens}
        </ul>
    </section>'''


OFERTAS = [
    ('Mentoria individual', '/mentoria/', 'Para professores, coordenadores e gestores',
     'Encontros on-line de 1 hora para usar IA com segurança e ética no seu planejamento, com o seu material real.',
     'A partir de R$ 200 a sessão'),
    ('Formação continuada em IA', '/formacao-continuada/', 'Para escolas, secretarias e redes de ensino',
     'Diagnóstico, oficinas com o material da escola, regras de uso e retorno depois de 30 dias.',
     'Redes: R$ 2.000 por 8 horas · Escolas: R$ 300 por hora'),
    ('Formação em tecnologias educacionais', '/formacao-tecnologias-educacionais/', 'Para professores e equipes',
     'Turma virtual, formulários, criação de material, Computação da BNCC e acessibilidade, na prática.',
     'Proposta conforme o formato'),
    ('Computação e IA para escolas e redes', '/para-escolas/', 'Para direções e coordenações',
     'Material gratuito da BNCC Computação, guia de implantação e formação da equipe, em um só lugar.',
     'Material gratuito e formação sob proposta'),
]


def pagina_ofertas(cfg):
    site = cfg['site']
    url = f'{site}/formacao-e-mentoria/'
    titulo = 'Formação e mentoria para professores'
    descricao = ('Mentoria para professores a partir de R$ 200 a sessão e formação de professores em IA e tecnologias '
                 'educacionais para escolas e redes, com Júlia Quoos.')
    imagem = f'{site}/blog/img/dia07-mentoria.png'
    cartoes = '\n'.join(f'''        <li class="oferta"><a href="{h}">
            <p class="oferta-publico">{esc(pub)}</p>
            <h3>{esc(n)}</h3>
            <p>{esc(t)}</p>
            <p class="oferta-preco">{esc(pr)}</p>
        </a></li>''' for n, h, pub, t, pr in OFERTAS)
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'CollectionPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'author': {'@id': AUTORA['@id']},
                'hasPart': [{'@type': 'Service', 'name': n, 'url': f'{site}{h}'} for n, h, *_ in OFERTAS],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Formação e mentoria', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Formação e mentoria</li></ol></nav>
    <p class="rotulo">Formação e mentoria</p>
    <h1>Formação e mentoria para <span class="marca">professores</span></h1>
    <p class="linha-fina">Computação e IA na escola, do plano de aula à formação do professor. Escolha pelo tamanho do grupo: sozinho, com a equipe da escola ou com a rede inteira.</p>
    <p class="topo-contato"><a class="btn98 escuro" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Forma%C3%A7%C3%A3o%20e%20mentoria." target="_blank" rel="noopener">Conversar no WhatsApp<span class="sr-only"> (abre em nova aba)</span></a> <a class="btn98" href="#conversar">Outras formas de contato</a></p>
    <div class="artigo">
    <ul class="ofertas">
{cartoes}
    </ul>
    <h2>Como escolher</h2>
    <ul>
    <li><strong>Você quer começar ou destravar sozinho:</strong> <a href="/mentoria/">mentoria individual</a>.</li>
    <li><strong>A escola quer formar a equipe toda:</strong> <a href="/formacao-tecnologias-educacionais/">formação em tecnologias educacionais</a> ou <a href="/formacao-continuada/">formação continuada em IA</a>.</li>
    <li><strong>A secretaria ou a coordenação precisa implantar a Computação da BNCC:</strong> comece por <a href="/para-escolas/">escolas e redes</a>.</li>
    </ul>
    <p>Antes de contratar, dá para conhecer o trabalho pelo <a href="/material-didatico/">material didático gratuito</a>, pelo guia <a href="/ia-pra-prof/">IA pra Prof</a> e pelo <a href="/mundo/">Mundo</a>.</p>
    </div>
    {secao_provas()}
    {quem_conduz()}
    <section class="chamada" aria-labelledby="conversar">
        <h2 id="conversar">Vamos conversar</h2>
        <p>Conte se é para você, para a escola ou para a rede, e eu respondo com o formato que faz mais sentido.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Forma%C3%A7%C3%A3o%20e%20mentoria." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Forma%C3%A7%C3%A3o%20e%20mentoria">Enviar e-mail</a>
    </section>
</article>'''
    head = cabeca('Formação e mentoria para professores | Júlia Quoos', descricao, url, imagem,
                  'Os três formatos: professor, escola e rede', 'website', ld)
    return head + '\n' + moldura('formacao-e-mentoria.html', 'ohtopico.com.br/formacao-e-mentoria', '/', conteudo, 'Pronto', 'ofertas')


def pagina_mentoria(cfg, dims):
    site = cfg['site']
    url = f'{site}/mentoria/'
    corpo = (AQUI / 'conteudo' / 'mentoria.html').read_text(encoding='utf-8').strip()
    m = cfg.get('mentoria', {})
    fig = figura({'imagem': 'dia07-mentoria.png',
                  'alt': 'Os três formatos: professor, mentoria individual, sai com um banco de prompts da sua disciplina; '
                         'escola, oficina para a equipe, cada professor sai com um material pronto; '
                         'rede, formação continuada, com diagnóstico, oficinas e retorno em 30 dias.',
                  'legenda': 'Os três formatos. A mentoria é o individual; para escolas e redes, veja a formação continuada.'}, dims['dia07-mentoria.png'])
    corpo = corpo.replace('<!--IMAGEM-->', fig)
    pendente = 'class="pendente"' in corpo
    descricao = ('Mentoria para professores em IA com Júlia Quoos: encontros on-line individuais para professores, '
                 'coordenadores e gestores usarem IA com ética e segurança.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Service',
                '@id': url + '#servico',
                'name': 'Mentoria para professores em IA',
                'alternateName': 'Mentoria individual de IA para professores',
                'serviceType': 'Mentoria individual em inteligência artificial para professores',
                'description': descricao,
                'url': url,
                'provider': AUTORA,
                'areaServed': {'@type': 'State', 'name': 'Rio Grande do Sul'},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'availableChannel': {'@type': 'ServiceChannel', 'serviceUrl': url, 'availableLanguage': 'pt-BR'},
                'isRelatedTo': {'@type': 'Service', '@id': f'{site}/formacao-continuada/#servico',
                                'name': 'Formação continuada de professores em IA'},
                'offers': {'@type': 'Offer', 'priceCurrency': 'BRL',
                           'priceSpecification': {'@type': 'UnitPriceSpecification', 'minPrice': 200, 'priceCurrency': 'BRL',
                                                  'unitText': 'sessão de 1 hora'},
                           'description': 'A partir de R$ 200 a sessão on-line de 1 hora; pacotes com mais encontros sob proposta.'},
                'inLanguage': 'pt-BR',
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Formação e mentoria', 'item': f'{site}/formacao-e-mentoria/'},
                    {'@type': 'ListItem', 'position': 3, 'name': 'Mentoria', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li><a href="/formacao-e-mentoria/">Formação e mentoria</a></li><li aria-current="page">Mentoria</li></ol></nav>
    <p class="rotulo">Mentoria</p>
    <h1>Mentoria para professores em <span class="marca">IA</span></h1>
    <p class="linha-fina">Mentoria individual e on-line para professores, coordenadores e gestores: encontros para você usar inteligência artificial com segurança, ética e propósito pedagógico. Sem promessas mágicas e sem lista de ferramentas da moda: fundamentos, prática com o seu material real e acompanhamento. A partir de R$ 200 a sessão de 1 hora.</p>
    <p class="topo-contato"><a class="btn98 escuro" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Mentoria%20de%20IA%20para%20professores." target="_blank" rel="noopener">Conversar no WhatsApp<span class="sr-only"> (abre em nova aba)</span></a> <a class="btn98" href="#conversar">Outras formas de contato</a></p>
    <div class="artigo">
{corpo}
    </div>
    {secao_provas()}
    <section class="chamada" aria-labelledby="conversar">
        <h2 id="conversar">Vamos conversar</h2>
        <p>Conte um pouco sobre a sua disciplina ou função e eu respondo com uma proposta. A sessão custa a partir de R$ 200. Os horários são combinados pelo WhatsApp: mande o dia e o turno que preferir e eu confirmo.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Mentoria%20de%20IA%20para%20professores." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Mentoria%20de%20IA%20para%20professores">Enviar e-mail</a>
    </section>
</article>'''
    robots = 'noindex, follow' if pendente else 'index, follow'
    head = cabeca('Mentoria para professores: IA na prática | Júlia Quoos', descricao, url,
                  f'{site}/blog/img/dia07-mentoria.png', 'Os três formatos da mentoria', 'website', ld, robots)
    return head + '\n' + moldura('mentoria.exe', 'ohtopico.com.br/mentoria', '/', conteudo, 'Pronto', 'mentoria'), pendente


TECNOLOGIAS_IMAGEM = 'formacao-tecnologias-educacionais/og-formacao-tecnologias-educacionais.jpg'


def pagina_tecnologias(cfg):
    site = cfg['site']
    url = f'{site}/formacao-tecnologias-educacionais/'
    corpo = (AQUI / 'conteudo' / 'formacao-tecnologias-educacionais.html').read_text(encoding='utf-8').strip()
    titulo = 'Formação de professores em tecnologias educacionais'
    descricao = ('Treinamento de professores em tecnologias educacionais com Júlia Quoos: turma virtual, formulários, IA, '
                 'BNCC Computação e acessibilidade.')
    imagem = f'{site}/{TECNOLOGIAS_IMAGEM}'
    alt = ('Card com o título Formação em tecnologias educacionais, a frase Treinamento prático para professores e equipes, '
           'e uma captura do guia Tech pra Prof.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Service',
                '@id': url + '#servico',
                'name': titulo,
                'alternateName': 'Treinamento de professores em tecnologias educacionais',
                'serviceType': 'Formação de professores em tecnologias educacionais',
                'description': descricao,
                'url': url,
                'image': imagem,
                'provider': AUTORA,
                'areaServed': [{'@type': 'State', 'name': 'Rio Grande do Sul'}, {'@type': 'Country', 'name': 'Brasil'}],
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'availableChannel': {'@type': 'ServiceChannel', 'serviceUrl': url, 'availableLanguage': 'pt-BR'},
                'isRelatedTo': [{'@type': 'Service', '@id': f'{site}/mentoria/#servico', 'name': 'Mentoria para professores em IA'},
                                {'@type': 'Service', '@id': f'{site}/formacao-continuada/#servico',
                                 'name': 'Formação continuada de professores em IA'}],
                'inLanguage': 'pt-BR',
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Formação em tecnologias educacionais', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Formação em tecnologias educacionais</li></ol></nav>
    <p class="rotulo">Formação</p>
    <h1>Formação de professores em tecnologias <span class="marca">educacionais</span></h1>
    <p class="linha-fina">Treinamento prático para professores, coordenadores e equipes usarem a tecnologia no planejamento, na aula e na avaliação: turma virtual, formulários, criação de material, IA, Computação da BNCC e acessibilidade. Sem lista de ferramentas da moda: o que resolve as tarefas reais da sua escola, com prática e acompanhamento.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="conversar">
        <h2 id="conversar">Vamos conversar</h2>
        <p>Conte a sua disciplina ou função, ou o tamanho da equipe e os temas que interessam, e eu respondo com uma proposta.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Forma%C3%A7%C3%A3o%20de%20professores%20em%20tecnologias%20educacionais." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Forma%C3%A7%C3%A3o%20de%20professores%20em%20tecnologias%20educacionais">Enviar e-mail</a>
    </section>
</article>'''
    head = cabeca('Formação de professores em tecnologias educacionais', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('tecnologias.exe', 'ohtopico.com.br/formacao-tecnologias-educacionais', '/', conteudo, 'Pronto', 'tecnologias')


FORMACAO_IMAGEM = 'dia30-guia.png'
DIAGNOSTICO_IMAGEM = 'dia02-diagnostico.png'


def perguntas_frequentes(corpo):
    """Pares (pergunta, resposta) da seção Perguntas frequentes, para o FAQPage."""
    secao = corpo.split('<h2>Perguntas frequentes</h2>', 1)[1]
    limpar = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t)).strip()
    return [(limpar(q), limpar(r)) for q, r in re.findall(r'<h3>(.*?)</h3>\s*<p>(.*?)</p>', secao, re.S)]


def pagina_formacao(cfg, dims):
    site = cfg['site']
    url = f'{site}/formacao-continuada/'
    corpo = (AQUI / 'conteudo' / 'formacao-continuada.html').read_text(encoding='utf-8').strip()
    alt = ('Card com o título Formação continuada em IA: o caminho, e cinco etapas numeradas: 1, Diagnóstico: o que a equipe '
           'já usa e o que preocupa; 2, Formato: oficina, curso ou mentoria, critérios para escolher; 3, Regras: pacto da escola, '
           'LGPD e as diretrizes nacionais; 4, Prática com apoio: tarefas reais da semana, com acompanhamento; 5, Avaliação: '
           'reação, aprendizagem, uso e resultado. No rodapé: Formação é processo, não evento. Assinatura Júlia Roberta Quoos Alves, ohtopico.com.br.')
    fig = figura({'imagem': FORMACAO_IMAGEM, 'alt': alt,
                  'legenda': 'O caminho da formação continuada em IA, em cinco etapas.'}, dims[FORMACAO_IMAGEM])
    corpo = corpo.replace('<!--IMAGEM-->', fig)
    corpo = corpo.replace('<!--DIAGNOSTICO-->', figura({
        'imagem': DIAGNOSTICO_IMAGEM,
        'alt': 'Cartão para enviar à equipe antes do primeiro encontro, com as mesmas 5 perguntas de diagnóstico da lista acima '
               'e a frase: as respostas dizem a primeira tarefa.',
        'legenda': 'Salve o cartão e mande para a equipe antes do primeiro encontro.'}, dims[DIAGNOSTICO_IMAGEM]))
    titulo = 'Formação continuada de professores em IA'
    descricao = 'Formação de professores em IA para escolas e redes de ensino do RS, em cinco etapas: diagnóstico, formato, regras, prática com apoio e avaliação.'
    w, h = dims[FORMACAO_IMAGEM]
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{site}/blog/img/{FORMACAO_IMAGEM}', 'width': w, 'height': h},
                'about': {'@id': url + '#servico'},
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'Service',
                '@id': url + '#servico',
                'name': titulo,
                'serviceType': 'Formação continuada de professores em inteligência artificial',
                'description': descricao,
                'url': url,
                'provider': AUTORA,
                'areaServed': {'@type': 'State', 'name': 'Rio Grande do Sul'},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'availableChannel': {'@type': 'ServiceChannel', 'serviceUrl': url,
                                     'availableLanguage': 'pt-BR'},
                'isRelatedTo': {'@type': 'Service', '@id': f'{site}/mentoria/#servico', 'name': 'Mentoria para professores em IA'},
                'offers': [
                    {'@type': 'Offer', 'name': 'Pacote para redes municipais: 8 horas de formação', 'price': 2000, 'priceCurrency': 'BRL',
                     'url': f'{site}/formacao-para-redes/',
                     'description': 'Diagnóstico, 8 horas de formação, combinado de uso de IA e retorno em 30 dias. '
                                    'Deslocamento, alimentação e hospedagem, quando aplicáveis, são cobrados à parte.'},
                    {'@type': 'Offer', 'name': 'Escolas e outras cargas horárias', 'priceCurrency': 'BRL',
                     'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': 300, 'priceCurrency': 'BRL',
                                            'unitText': 'hora de formação'},
                     'description': 'Deslocamento, alimentação e hospedagem, quando aplicáveis, são cobrados à parte.'},
                ],
                'inLanguage': 'pt-BR',
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Formação continuada', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Formação continuada</li></ol></nav>
    <p class="rotulo">Formação continuada</p>
    <h1>Formação continuada de professores em <span class="marca">IA</span></h1>
    <p class="linha-fina">Formação de professores em IA para escolas, secretarias de educação e redes de ensino que querem usar inteligência artificial com segurança, ética e propósito pedagógico. Uma formação com diagnóstico, prática com o material real da escola e acompanhamento depois dos encontros.</p>
    <div class="artigo">
{corpo}
    </div>
    {secao_provas()}
    <section class="chamada" aria-labelledby="planejar">
        <h2 id="planejar">Planejar a formação da sua equipe</h2>
        <p>Conte o tamanho da equipe, as etapas de ensino e o que já foi feito com IA na escola ou na rede. A resposta vem com uma proposta de formato e de cronograma.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Forma%C3%A7%C3%A3o%20continuada%20de%20professores%20em%20IA." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Forma%C3%A7%C3%A3o%20continuada%20de%20professores%20em%20IA">Enviar e-mail</a>
    </section>
</article>'''
    head = cabeca('Formação de professores em IA para escolas | Júlia Quoos', descricao, url, f'{site}/blog/img/{FORMACAO_IMAGEM}', alt, 'website',
                  f'<meta property="og:image:width" content="{w}">\n<meta property="og:image:height" content="{h}">\n' + ld)
    return head + '\n' + moldura('guia-formacao.html', 'ohtopico.com.br/formacao-continuada', '/', conteudo, 'Pronto', 'formacao')


def pagina_computacao(cfg):
    site = cfg['site']
    url = f'{site}/computacao-na-escola/'
    corpo = (AQUI / 'conteudo' / 'computacao-na-escola.html').read_text(encoding='utf-8').strip()
    titulo = 'Como implantar Computação na escola'
    descricao = ('Computação na escola: o que a BNCC pede, três formatos possíveis, como fazer sem laboratório e um roteiro '
                 'em seis passos para a coordenação.')
    imagem = f'{site}/computacao-na-escola/og-computacao-na-escola.jpg'
    alt = ('Card com o título Computação na escola, a frase O que a BNCC pede, formatos possíveis e um roteiro em seis passos, '
           'e uma captura da página BNCC Computação.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'about': {'@type': 'Thing', 'name': 'Computação na Educação Básica (complemento da BNCC)'},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'administrator'},
                'author': {'@id': AUTORA['@id']},
                'isPartOf': {'@type': 'WebSite', '@id': f'{site}/#site'},
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Computação na escola', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Computação na escola</li></ol></nav>
    <p class="rotulo">Guia para escolas</p>
    <h1>Como implantar Computação na <span class="marca">escola</span></h1>
    <p class="linha-fina">Um guia para coordenadores, diretores e secretarias de educação que precisam colocar a Computação da BNCC no currículo: o que a norma pede, os formatos possíveis, o que fazer sem laboratório ou sem professor da área e um roteiro em seis passos.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="levar-escola">
        <h2 id="levar-escola">Levar para a sua escola ou rede</h2>
        <p>Material gratuito, guia e formação da equipe estão reunidos na página <a href="/para-escolas/">para escolas e redes de ensino</a>. Conte as etapas de ensino e o que a escola já tem, e a resposta vem com uma proposta de formato.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Computa%C3%A7%C3%A3o%20na%20escola." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Computa%C3%A7%C3%A3o%20na%20escola">Enviar e-mail</a>
    </section>
</article>'''
    head = cabeca(titulo + ' | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('guia-computacao.html', 'ohtopico.com.br/computacao-na-escola', '/', conteudo, 'Pronto', 'computacao')


GUIA_BNCC_PDF = 'guia-professor-computacao-bncc.pdf'


def pagina_guia_bncc(cfg):
    site = cfg['site']
    url = f'{site}/guia-computacao-bncc/'
    corpo = (AQUI / 'conteudo' / 'guia-computacao-bncc.html').read_text(encoding='utf-8').strip()
    pdf = AQUI.parents[1] / 'guia-computacao-bncc' / GUIA_BNCC_PDF
    mb = f'{pdf.stat().st_size / 1e6:.1f}'.replace('.', ',') + ' MB' if pdf.exists() else 'PDF'
    titulo = 'Guia do professor: Computação na BNCC'
    descricao = ('Guia gratuito em PDF para professores: os três eixos da Computação na BNCC com exemplos de sala, a progressão '
                 'da Educação Infantil ao Ensino Médio, planejamento, avaliação e 12 atividades com e sem tela para imprimir.')
    imagem = f'{site}/guia-computacao-bncc/og-guia-computacao-bncc.jpg'
    alt = ('Capa do Guia do professor: Computação na BNCC, com os eixos Pensamento computacional, Mundo digital e Cultura digital, '
           'e o texto PDF gratuito, 41 páginas, 12 atividades com e sem tela para imprimir.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': ['LearningResource', 'Book'],
                '@id': url + '#guia',
                'name': titulo,
                'description': descricao,
                'url': url,
                'inLanguage': 'pt-BR',
                'image': imagem,
                'author': AUTORA,
                'isAccessibleForFree': True,
                'license': 'https://creativecommons.org/licenses/by-nc-sa/4.0/',
                'numberOfPages': 41,
                'bookFormat': 'https://schema.org/EBook',
                'learningResourceType': 'Guia do professor',
                'educationalLevel': ['Educação Infantil', 'Ensino Fundamental', 'Ensino Médio'],
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'about': {'@type': 'Thing', 'name': 'Computação na Educação Básica (complemento da BNCC)'},
                'encoding': {'@type': 'MediaObject', 'contentUrl': url + GUIA_BNCC_PDF, 'encodingFormat': 'application/pdf'},
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Computação na escola', 'item': f'{site}/computacao-na-escola/'},
                    {'@type': 'ListItem', 'position': 3, 'name': 'Guia do professor', 'item': url},
                ],
            },
        ],
    })
    zap = ('https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia.%20Vim%20pelo%20guia%20do%20professor%20de%20'
           'Computa%C3%A7%C3%A3o%20na%20BNCC%20e%20quero%20conversar%20sobre%20forma%C3%A7%C3%A3o.')
    baixar = (f'<a class="btn98 escuro" href="/guia-computacao-bncc/{GUIA_BNCC_PDF}" download '
              f'data-evento="download_guia_bncc">Baixar o guia grátis (PDF, {mb})</a>')
    conteudo = f'''<article class="texto">
    <style>
    .guia-topo {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 32px; align-items: center; margin-bottom: 8px; }}
    .guia-capa {{ display: block; width: 100%; max-width: 330px; height: auto; margin: 0 auto; border: 1.5px solid var(--ink); border-radius: 10px; box-shadow: 6px 6px 0 var(--ink); background: #fff; }}
    .guia-fatos {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 14px 0 18px; padding: 0; list-style: none; }}
    .guia-fatos li {{ font-size: 14px; border: 1.5px solid var(--ink); border-radius: 99px; padding: 3px 12px; }}
    .guia-paginas {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin: 18px 0 8px; }}
    .guia-paginas figure {{ margin: 0; }}
    .guia-paginas img {{ display: block; width: 100%; height: auto; border: 1.5px solid var(--ink); border-radius: 8px; background: #fff; }}
    .guia-paginas figcaption {{ font-size: 14px; color: var(--ink-2); margin-top: 6px; }}
    @media (max-width: 760px) {{ .guia-topo {{ grid-template-columns: 1fr; }} .guia-paginas {{ grid-template-columns: 1fr; }} }}
    </style>
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li><a href="/computacao-na-escola/">Computação na escola</a></li><li aria-current="page">Guia do professor</li></ol></nav>
    <div class="guia-topo">
      <div>
        <p class="rotulo">Material gratuito · PDF para imprimir</p>
        <h1>Guia do professor: <span class="marca">Computação na BNCC</span></h1>
        <p class="linha-fina">Como transformar as habilidades de Computação da BNCC em aulas: os três eixos com exemplos de sala, a progressão de cada etapa, um roteiro para planejar, uma rubrica para avaliar e 12 atividades com e sem tela, da Educação Infantil ao Ensino Médio.</p>
        <ul class="guia-fatos"><li>41 páginas</li><li>12 atividades com folha do estudante</li><li>Com e sem tela</li><li>Gabaritos</li><li>Sem cadastro</li></ul>
        <p>{baixar}</p>
      </div>
      <img class="guia-capa" src="/guia-computacao-bncc/capa-guia-professor-computacao-bncc.webp" width="600" height="849" alt="Capa do Guia do professor: Computação na BNCC, com os três eixos, os números 3 eixos, 12 atividades e 2 versões de cada atividade, e a assinatura Júlia Roberta Quoos Alves.">
    </div>
    <div class="guia-paginas">
      <figure><img src="/guia-computacao-bncc/pagina-eixo.webp" width="700" height="990" loading="lazy" alt="Página do eixo Pensamento computacional, com os quatro conceitos e exemplos por etapa."><figcaption>Um eixo por página, com exemplos de cada etapa.</figcaption></figure>
      <figure><img src="/guia-computacao-bncc/pagina-atividade.webp" width="700" height="990" loading="lazy" alt="Orientação para o professor da atividade O caminho até a horta, com versão sem tela, versão com tela, avaliação e gabarito."><figcaption>Orientação para o professor, com e sem tela.</figcaption></figure>
      <figure><img src="/guia-computacao-bncc/pagina-folha.webp" width="700" height="990" loading="lazy" alt="Folha do estudante da mesma atividade, com malha, setas para recortar e espaço para colar."><figcaption>Folha do estudante, pronta para imprimir.</figcaption></figure>
    </div>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="baixar-guia">
        <h2 id="baixar-guia">Baixe o guia e leve para a sua escola</h2>
        <p>O guia é gratuito e pode ser distribuído para as escolas da rede. Para ir além da primeira aula, com formação da equipe e plano para o ano inteiro, fale comigo pelo WhatsApp.</p>
        {baixar}
        <a class="btn98" href="{zap}" target="_blank" rel="noopener">Conversar sobre formação<span class="sr-only"> (abre em nova aba)</span></a>
    </section>
</article>'''
    head = cabeca(titulo + ' (PDF grátis) | Júlia Quoos', descricao, url, imagem, alt, 'website', OG_1200 + ld)
    return head + '\n' + moldura('guia-do-professor.pdf', 'ohtopico.com.br/guia-computacao-bncc', '/', conteudo, 'Pronto', 'computacao')


def pagina_lei_celular(cfg):
    site = cfg['site']
    url = f'{site}/lei-do-celular-nas-escolas/'
    corpo = (AQUI / 'conteudo' / 'lei-do-celular-nas-escolas.html').read_text(encoding='utf-8').strip()
    titulo = 'Lei do celular nas escolas: guia para professores'
    descricao = ('O que a Lei 15.100/2025 diz sobre celular na escola, quando o uso pedagógico vale e atividades '
                 'de cultura digital da BNCC Computação do 6º ano ao Ensino Médio.')
    imagem = f'{site}/lei-do-celular-nas-escolas/og-lei-do-celular-nas-escolas.jpg'
    alt = ('Card com o título Lei do celular nas escolas, a frase O que a Lei 15.100 permite e atividades de cultura digital '
           'da BNCC, e uma captura da página BNCC Computação.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'about': [{'@type': 'Legislation', 'name': 'Lei nº 15.100, de 13 de janeiro de 2025', 'legislationIdentifier': 'Lei 15.100/2025',
                           'url': 'https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15100.htm'},
                          {'@type': 'Thing', 'name': 'Cultura digital (BNCC Computação)'}],
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'author': {'@id': AUTORA['@id']},
                'isPartOf': {'@type': 'WebSite', '@id': f'{site}/#site'},
                'relatedLink': [f'{site}/material-didatico/bncc/', f'{site}/computacao-na-escola/'],
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Lei do celular nas escolas', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Lei do celular nas escolas</li></ol></nav>
    <p class="rotulo">Guia para professores</p>
    <h1>Lei do celular nas escolas: guia para <span class="marca">professores</span></h1>
    <p class="linha-fina">O que a Lei 15.100/2025 e o decreto que a regulamenta dizem, quando o celular pode entrar na aula e três atividades de cultura digital ligadas à BNCC Computação, para o 6º ao 9º ano e o Ensino Médio.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="levar-escola">
        <h2 id="levar-escola">Formação da equipe sobre a lei</h2>
        <p>O decreto pede formação dos professores para o uso seguro, responsável e equilibrado dos aparelhos. A <a href="/formacao-continuada/">formação continuada</a> pode incluir esse tema, junto com Computação e IA. Conte as etapas de ensino e o que a escola já definiu no regimento.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Lei%20do%20celular%20nas%20escolas." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Lei%20do%20celular%20nas%20escolas">Enviar e-mail</a>
    </section>
</article>'''
    head = cabeca('Lei do celular nas escolas: guia | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('lei-celular.html', 'ohtopico.com.br/lei-do-celular-nas-escolas', '/', conteudo, 'Pronto', 'celular')


MATEMATICA_ADAPTADA_CSS = """<style>
.artigo .fichas-adaptadas { display: grid; gap: 14px; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); list-style: none; margin: 0 0 20px; padding: 0; }
.artigo .fichas-adaptadas li { border: 1.5px solid var(--ink); border-radius: 18px; display: flex; flex-direction: column; font-size: 15px; margin: 0; padding: 14px 16px; }
.artigo .fichas-adaptadas li::marker { content: none; }
.fichas-adaptadas h4 { font: 800 18px/1.25 var(--display); margin: 0 0 6px; }
.fichas-adaptadas h4 a { color: var(--ink); text-decoration: none; }
.fichas-adaptadas h4 a:hover { text-decoration: underline; }
.mapa-ano { border: 1.5px solid var(--ink); border-radius: 14px; margin: 0 0 10px; padding: 8px 14px; }
.mapa-ano summary { cursor: pointer; font: 800 18px var(--display); }
.revisao-ano { border: 1.5px dashed var(--ink); border-radius: 14px; margin: 0 0 20px; padding: 8px 14px; }
.revisao-ano summary { cursor: pointer; font-size: 16px; font-weight: 600; margin-bottom: 8px; }
.mapa-rolagem { overflow-x: auto; }
.mapa-bncc { border-collapse: collapse; font-size: 14px; margin: 10px 0 4px; width: 100%; }
.mapa-bncc th, .mapa-bncc td { border-bottom: 1px solid var(--line); padding: 6px 8px; text-align: left; vertical-align: top; }
.mapa-bncc tr.unidade th { background: var(--mark-soft); font-weight: 600; }
.mapa-bncc td:first-child { white-space: nowrap; }
.mapa-bncc .em-breve { color: var(--ink-2); font-style: italic; }
.artigo .fichas-adaptadas p { font-size: 15px; line-height: 1.5; margin: 0 0 8px; }
.artigo .fichas-adaptadas .meta { color: var(--ink-2); font-size: 13px; margin-top: auto; }
</style>"""


def cartoes_matematica_adaptada():
    """Cartões das fichas (agrupados por ano) e o mapa da BNCC, a partir de _fonte/matematica-adaptada/indice.json."""
    dados = json.loads((AQUI.parent / 'matematica-adaptada' / 'indice.json').read_text(encoding='utf-8'))
    fichas, mapa = dados['fichas'], dados['mapa']
    titulos = {f['slug']: f['titulo'] for f in fichas}
    revisoes = {f['slug']: f.get('revisao', False) for f in fichas}
    grupos = {}
    for f in fichas:
        grupos.setdefault(f['ano'], []).append(f)
    partes = []
    for ano in sorted(grupos, key=lambda a: a or 99):
        def cartao(f):
            versoes = 'versões A, B e C' if 'A' in f['versoes'] else f'{len(f["versoes"])} folhas'
            return (f'<li><h4><a href="/matematica-adaptada/fichas/{f["slug"]}/">{esc(f["titulo"])}</a></h4>'
                    f'<p>{esc(f["resumo"])}</p>'
                    f'<p class="meta">{esc(f["anos"])} · {", ".join(f["habilidades"])} · {versoes} + orientações · PDF</p></li>')
        nome = f'{ano}º ano' if ano else 'Para todos os anos'
        unicas = [f for f in grupos[ano] if not f.get('revisao')]
        revisao = [f for f in grupos[ano] if f.get('revisao')]
        html = f'<h3 id="fichas-{ano or "apoio"}">{nome}</h3>'
        if unicas:
            html += '<ul class="fichas-adaptadas">' + ''.join(cartao(f) for f in unicas) + '</ul>'
        if revisao:
            html += (f'<details class="revisao-ano"><summary>Fichas de revisão do {nome} ({len(revisao)}), cada uma juntando habilidades de um mesmo tema</summary>'
                     '<ul class="fichas-adaptadas">' + ''.join(cartao(f) for f in revisao) + '</ul></details>')
        partes.append(html)
    cartoes = ''.join(partes)

    blocos = []
    for ano in range(1, 10):
        hs = [h for h in mapa if h['ano'] == ano]
        feitas = sum(1 for h in hs if h['fichas'])
        linhas = []
        for un in dados['unidades']:
            doano = [h for h in hs if h['unidade'] == un]
            if not doano:
                continue
            linhas.append(f'<tr class="unidade"><th colspan="3">{esc(un)}</th></tr>')
            for h in doano:
                ordem = sorted(h['fichas'], key=lambda sl: revisoes.get(sl, False))
                fichas_h = ', '.join((f'<a href="/matematica-adaptada/fichas/{sl}/">{esc(titulos[sl])}</a>' + (' (revisão)' if revisoes.get(sl) else '')) for sl in ordem) or '<span class="em-breve">em preparação</span>'
                linhas.append(f'<tr><td><b>{h["codigo"]}</b></td><td>{esc(h["texto"])}</td><td>{fichas_h}</td></tr>')
        blocos.append(f'<details class="mapa-ano"{" open" if ano == 1 else ""}><summary>{ano}º ano · {feitas} de {len(hs)} habilidades com ficha</summary>'
                      f'<div class="mapa-rolagem"><table class="mapa-bncc"><thead><tr><th>Código</th><th>Habilidade</th><th>Ficha</th></tr></thead>'
                      f'<tbody>{"".join(linhas)}</tbody></table></div></details>')
    total = sum(1 for h in mapa if h['fichas'])
    mapa_html = (f'<p>O mapa abaixo lista as {len(mapa)} habilidades de Matemática da BNCC do 1º ao 9º ano, organizadas por unidade temática, '
                 f'e mostra a ficha adaptada de cada uma. Hoje, {total} habilidades já têm ficha; as demais estão em preparação e entram aos poucos, ano a ano. '
                 'Do 1º ao 5º ano, o texto é um resumo da habilidade; do 6º ao 9º, é o texto da BNCC.</p>' + ''.join(blocos))
    return fichas, cartoes, mapa_html


def pagina_matematica_adaptada(cfg):
    site = cfg['site']
    url = f'{site}/matematica-adaptada/'
    indice, cartoes, mapa_html = cartoes_matematica_adaptada()
    corpo = (AQUI / 'conteudo' / 'matematica-adaptada.html').read_text(encoding='utf-8').strip()
    titulo = 'Matemática adaptada: como usar o material com alunos com diferentes necessidades'
    descricao = ('Como usar as fichas de matemática adaptadas para alunos com diferentes necessidades: '
                 'versões A, B e C, princípios do DUA e o que ajuda em cada caso.')
    imagem = f'{site}/matematica-adaptada/og-matematica-adaptada.jpg'
    alt = 'Card com o título Matemática adaptada e a captura de uma ficha para imprimir com três níveis de apoio.'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'about': [{'@type': 'Thing', 'name': n} for n in ('Educação inclusiva', 'Matemática adaptada', 'Síndrome de Down', 'Transtorno do espectro autista', 'TDAH')],
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'author': {'@id': AUTORA['@id']},
                'isPartOf': {'@type': 'WebSite', '@id': f'{site}/#site'},
                'relatedLink': f'{site}/material-adaptado/',
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Matemática adaptada', 'item': url},
                ],
            },
        ],
    })
    corpo = corpo.replace('<!--FICHAS-->', cartoes).replace('<!--MAPA-->', mapa_html)
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Matemática adaptada</li></ol></nav>
    <p class="rotulo">Como usar o material adaptado</p>
    <h1>Matemática <span class="marca">adaptada</span></h1>
    <p class="linha-fina">Orientações para usar as fichas de matemática adaptadas para alunos com diferentes necessidades. As fichas, com três versões da mesma atividade, ficam no <a href="/material-adaptado/">Material adaptado</a>.</p>
    <p class="linha-fina">Por <a href="/blog/quem-e-julia-quoos/" rel="author">Júlia Roberta Quoos Alves</a></p>
    <p class="ir-repositorio"><a class="btn98" href="/material-adaptado/">Ver as {len(indice)} fichas no Material adaptado</a></p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="sugerir">
        <h2 id="sugerir">Sugira um material</h2>
        <p>Precisa de uma ficha adaptada para um conteúdo ou para um estudante específico? Conte o conteúdo, o ano e o tipo de apoio de que o estudante precisa.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20sugerir%20um%20material%20de%20matem%C3%A1tica%20adaptada." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Matem%C3%A1tica%20adaptada">Enviar e-mail</a>
    </section>
</article>'''
    head = cabeca('Matemática adaptada para imprimir | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld + '\n' + MATEMATICA_ADAPTADA_CSS)
    return head + '\n' + moldura('matematica-adaptada.html', 'ohtopico.com.br/matematica-adaptada', '/', conteudo, 'Pronto', 'adaptada')


def pagina_assistencia(cfg):
    site = cfg['site']
    url = f'{site}/assistencia-por-voz/'
    corpo = (AQUI / 'conteudo' / 'assistencia-por-voz.html').read_text(encoding='utf-8').strip()
    titulo = 'Assistência por voz para pessoas cegas'
    descricao = 'Protótipo do mestrado de Júlia Quoos: um site para celular que reconhece objetos, obstáculos, lugares e textos pela câmera e responde por voz.'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'about': {'@id': url + '#app'},
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'WebApplication',
                '@id': url + '#app',
                'name': 'Assistência por voz',
                'url': f'{site}/teste-mestrado/',
                'applicationCategory': 'AccessibilityApplication',
                'operatingSystem': 'Navegador do celular (Android e iPhone)',
                'isAccessibleForFree': True,
                'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'BRL'},
                'author': AUTORA,
                'inLanguage': 'pt-BR',
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Assistência por voz', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Assistência por voz</li></ol></nav>
    <p class="rotulo">Projeto pessoal</p>
    <h1>Assistência por voz para pessoas <span class="marca">cegas</span></h1>
    <p class="linha-fina">Um site para o celular que olha pela câmera e responde por voz: onde está a xícara, se o caminho está livre, o que diz uma placa, como chegar a um prédio. Gratuito, de código aberto e ainda em fase de testes.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="abrir-experimento">
        <h2 id="abrir-experimento">Abrir o experimento</h2>
        <p>Ao tocar em Começar, o navegador pede acesso à câmera e ao microfone. Nos pedidos de rua, também pede a localização. Leia antes o <a href="#aviso-seguranca">aviso sobre o protótipo</a> e <a href="#privacidade">o que acontece com os dados</a>.</p>
        <a class="btn98" href="/teste-mestrado/">Abrir a assistência por voz</a>
    </section>
</article>'''
    alt = 'Foto de Júlia Roberta Quoos Alves'
    head = cabeca(titulo + ' | Júlia Quoos', descricao, url, f'{site}/img/perfil.jpg', alt, 'website', ld)
    return head + '\n' + moldura('assistencia.exe', 'ohtopico.com.br/assistencia-por-voz', '/', conteudo, 'Pronto', 'assistencia')


PARA_ESCOLAS_IMAGEM = 'para-escolas/og-para-escolas.jpg'


def pagina_para_escolas(cfg):
    site = cfg['site']
    url = f'{site}/para-escolas/'
    corpo = (AQUI / 'conteudo' / 'para-escolas.html').read_text(encoding='utf-8').strip()
    titulo = 'Computação e IA para escolas e redes de ensino'
    descricao = ('Material gratuito de Computação da BNCC, guia de implantação e formação de professores em IA '
                 'para escolas, secretarias e redes de ensino.')
    imagem = f'{site}/{PARA_ESCOLAS_IMAGEM}'
    alt = ('Card com o título Escolas e redes: material gratuito da BNCC Computação, guia de implantação '
           'e formação de professores, com a página das habilidades da BNCC ao lado.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'administrator'},
                'author': {'@id': AUTORA['@id']},
                'relatedLink': [f'{site}/material-didatico/bncc/', f'{site}/computacao-na-escola/',
                                f'{site}/formacao-continuada/', f'{site}/mentoria/'],
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Para escolas e redes', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Para escolas e redes</li></ol></nav>
    <p class="rotulo">Para escolas e redes</p>
    <h1>Computação e IA para escolas e <span class="marca">redes de ensino</span></h1>
    <p class="linha-fina">Para direções, coordenações e secretarias de educação que precisam colocar a Computação da BNCC em prática: material gratuito para as aulas, um guia de implantação e formação para os professores.</p>
    <p class="topo-contato"><a class="btn98 escuro" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Computa%C3%A7%C3%A3o%20e%20IA%20para%20escolas%20e%20redes." target="_blank" rel="noopener">Conversar no WhatsApp<span class="sr-only"> (abre em nova aba)</span></a></p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="conversar">
        <h2 id="conversar">Conversar sobre a sua escola ou rede</h2>
        <p>Conte quantas escolas e professores são, as etapas de ensino e o que já foi feito com Computação e IA. A resposta vem com uma sugestão de por onde começar.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Computa%C3%A7%C3%A3o%20e%20IA%20para%20escolas%20e%20redes." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Computa%C3%A7%C3%A3o%20e%20IA%20para%20escolas%20e%20redes">Enviar e-mail</a>
        <p>Para receber os materiais novos e as datas do Mundo, siga o <a href="https://whatsapp.com/channel/0029VbE27754Y9ltvms5nG2g" target="_blank" rel="noopener">canal no WhatsApp</a>.</p>
    </section>
</article>'''
    head = cabeca('Computação e IA para escolas e redes | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('para-escolas.html', 'ohtopico.com.br/para-escolas', '/', conteudo, 'Pronto', 'escolas')


APOIE_IMAGEM = 'apoie/og-apoie.jpg'
REDES_IMAGEM = 'formacao-para-redes/og-formacao-para-redes.jpg'
CATARSE_PLANOS = 'https://www.catarse.com.br/ohtopico/plans?utm_source=site&amp;utm_medium=apoie'
OG_1200 = '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'


def pagina_apoie(cfg):
    site = cfg['site']
    url = f'{site}/apoie/'
    corpo = (AQUI / 'conteudo' / 'apoie.html').read_text(encoding='utf-8').strip()
    titulo = 'Apoie o projeto: os planos do clube no Catarse'
    descricao = ('Os cinco planos do clube no Catarse, de R$ 5 a R$ 300 por mês, o que cada um libera e como a senha '
                 'da área premium chega. O site continua gratuito para todas as escolas.')
    imagem = f'{site}/{APOIE_IMAGEM}'
    alt = 'Card com o título Apoie o projeto e os cinco planos do clube no Catarse, de R$ 5 a R$ 300 por mês.'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'author': {'@id': AUTORA['@id']},
                'relatedLink': ['https://www.catarse.com.br/ohtopico/plans', f'{site}/premium/'],
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Apoie o projeto', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Apoie o projeto</li></ol></nav>
    <p class="rotulo">Apoie o projeto</p>
    <h1>Apoie o material gratuito de <span class="marca">Computação e IA</span></h1>
    <p class="linha-fina">Planos mensais de R$ 5 a R$ 300 no Catarse. Quem apoia mantém o site gratuito para todas as escolas e entra na área premium, com recursos que crescem a cada plano.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="apoiar">
        <h2 id="apoiar">Escolher um plano</h2>
        <p>O apoio é mensal e pode ser cancelado quando quiser. A senha da área premium chega na mensagem do Catarse.</p>
        <a class="btn98" href="{CATARSE_PLANOS}" target="_blank" rel="noopener">Ver os planos no Catarse</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Apoio%20ao%20projeto">Tirar uma dúvida por e-mail</a>
    </section>
</article>'''
    head = cabeca('Apoie o projeto: planos do clube no Catarse | Júlia Quoos', descricao, url, imagem, alt, 'website', OG_1200 + ld)
    return head + '\n' + moldura('apoie.html', 'ohtopico.com.br/apoie', '/', conteudo, 'Pronto', 'apoie')


def pagina_formacao_redes(cfg):
    site = cfg['site']
    url = f'{site}/formacao-para-redes/'
    corpo = (AQUI / 'conteudo' / 'formacao-para-redes.html').read_text(encoding='utf-8').strip()
    titulo = 'Formação de professores em IA para redes municipais'
    descricao = ('8 horas de formação de professores em IA para redes municipais por R$ 2.000: programa dos encontros, '
                 'o que a rede recebe, como contratar e pedido de proposta.')
    imagem = f'{site}/{REDES_IMAGEM}'
    alt = ('Card com o título Formação em IA para a rede: 8 horas por R$ 2.000, com diagnóstico, quatro encontros, '
           'combinado de uso e retorno em 30 dias.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'about': {'@id': url + '#servico'},
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'Service',
                '@id': url + '#servico',
                'name': titulo,
                'serviceType': 'Formação de professores em inteligência artificial para redes municipais de ensino',
                'description': descricao,
                'url': url,
                'provider': AUTORA,
                'areaServed': {'@type': 'State', 'name': 'Rio Grande do Sul'},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'administrator'},
                'isRelatedTo': {'@type': 'Service', '@id': f'{site}/formacao-continuada/#servico',
                                'name': 'Formação continuada de professores em IA'},
                'offers': {'@type': 'Offer', 'name': 'Pacote para redes municipais: 8 horas de formação', 'price': 2000,
                           'priceCurrency': 'BRL', 'url': url,
                           'description': 'Diagnóstico, 8 horas de formação, combinado de uso de IA e retorno em 30 dias. '
                                          'Deslocamento, alimentação e hospedagem, quando aplicáveis, são cobrados à parte.'},
                'inLanguage': 'pt-BR',
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Formação continuada', 'item': f'{site}/formacao-continuada/'},
                    {'@type': 'ListItem', 'position': 3, 'name': 'Redes municipais', 'item': url},
                ],
            },
        ],
    })
    zap = ('https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20a%20proposta%20de%20'
           'forma%C3%A7%C3%A3o%20em%20IA%20para%20a%20rede%20municipal%20%288%20horas%29.')
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li><a href="/formacao-continuada/">Formação continuada</a></li><li aria-current="page">Redes municipais</li></ol></nav>
    <p class="rotulo">Formação para redes municipais</p>
    <h1>Formação de professores em IA para <span class="marca">redes municipais</span></h1>
    <p class="linha-fina">8 horas de formação por R$ 2.000, com diagnóstico da equipe, prática com o material real das escolas, um combinado de uso de IA para a rede e retorno em 30 dias. Presencial, on-line ou misto.</p>
    <p class="topo-contato"><a class="btn98 escuro" href="{zap}" target="_blank" rel="noopener">Pedir a proposta pelo WhatsApp<span class="sr-only"> (abre em nova aba)</span></a></p>
    <div class="artigo">
{corpo}
    </div>
    {secao_provas()}
    <section class="chamada" aria-labelledby="pedir">
        <h2 id="pedir">Pedir a proposta para a sua rede</h2>
        <p>Mande o município, o número de professores, o período e o formato desejados. A proposta escrita, com cronograma e valor total, vai por e-mail.</p>
        <a class="btn98" href="{zap}" target="_blank" rel="noopener">Pedir pelo WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Proposta%20de%20forma%C3%A7%C3%A3o%20em%20IA%20para%20a%20rede">Pedir por e-mail</a>
    </section>
</article>'''
    head = cabeca('Formação em IA para redes municipais | Júlia Quoos', descricao, url, imagem, alt, 'website', OG_1200 + ld)
    return head + '\n' + moldura('formacao-para-redes.html', 'ohtopico.com.br/formacao-para-redes', '/', conteudo, 'Pronto', 'formacao')


def pagina_privacidade(cfg):
    site = cfg['site']
    url = f'{site}/privacidade/'
    corpo = (AQUI / 'conteudo' / 'privacidade.html').read_text(encoding='utf-8').strip()
    titulo = 'Privacidade: o que o site mede e o que fica no seu aparelho'
    descricao = ('O que o site mede (Google Analytics, GoatCounter, pixel da Meta), o que fica só no seu navegador, '
                 'o Mundo da turma e como pedir a exclusão de dados.')
    imagem = f'{site}/img/og-site.jpg'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Privacidade', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Privacidade</li></ol></nav>
    <p class="rotulo">Privacidade</p>
    <h1>Privacidade: o que o site <span class="marca">mede</span></h1>
    <p class="linha-fina">Sem juridiquês: o que é contado, o que fica só no seu aparelho e para quem escrever.</p>
    <div class="artigo">
{corpo}
    </div>
</article>'''
    head = cabeca('Privacidade e medição de visitas | Júlia Quoos', descricao, url, imagem,
                  'Capa do site de Júlia Quoos: IA, Computação e Matemática', 'website', ld)
    return head + '\n' + moldura('privacidade.html', 'ohtopico.com.br/privacidade', '/', conteudo, 'Pronto', 'privacidade')


HORA_CODIGO_IMAGEM = 'hora-do-codigo/og-hora-do-codigo.jpg'


def pagina_hora_codigo(cfg):
    site = cfg['site']
    url = f'{site}/hora-do-codigo/'
    corpo = (AQUI / 'conteudo' / 'hora-do-codigo.html').read_text(encoding='utf-8').strip()
    titulo = 'Hora do Código 2026: roteiros do 6º ao 9º ano'
    descricao = ('Roteiros de 1 hora para a Hora do Código 2026 (7 a 13 de dezembro), um por ano do 6º ao 9º, '
                 'com jogos gratuitos e folha para imprimir.')
    imagem = f'{site}/{HORA_CODIGO_IMAGEM}'
    alt = ('Card com o título Hora do Código 2026: roteiros de 1 hora do 6º ao 9º ano com jogos gratuitos '
           'e folha para imprimir, com o jogo Robô Coletor ao lado.')
    roteiros = [('6º ano', 'Programar o robô'), ('7º ano', 'Caça aos bugs em Python'),
                ('8º ano', 'Filas, pilhas e recursão'), ('9º ano', 'Programar um chatbot')]
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'Event',
                '@id': url + '#semana',
                'name': 'Hora do Código 2026 na escola',
                'startDate': '2026-12-07',
                'endDate': '2026-12-13',
                'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
                'eventStatus': 'https://schema.org/EventScheduled',
                'isAccessibleForFree': True,
                'description': descricao,
                'image': imagem,
                'location': {'@type': 'Place', 'name': 'Escolas participantes',
                             'address': {'@type': 'PostalAddress', 'addressCountry': 'BR'}},
                'organizer': {'@id': AUTORA['@id']},
                'url': url,
            },
            {
                '@type': 'ItemList',
                '@id': url + '#roteiros',
                'name': 'Roteiros da Hora do Código 2026',
                'itemListElement': [{'@type': 'ListItem', 'position': i + 1,
                                     'item': {'@type': 'LearningResource', 'name': f'Hora do Código, {ano}: {nome}',
                                              'learningResourceType': 'Roteiro de aula', 'timeRequired': 'PT1H',
                                              'educationalLevel': f'Ensino Fundamental, {ano}',
                                              'isAccessibleForFree': True, 'inLanguage': 'pt-BR',
                                              'license': 'https://creativecommons.org/licenses/by-nc-sa/4.0/'}}
                                    for i, (ano, nome) in enumerate(roteiros)],
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Hora do Código 2026', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Hora do Código 2026</li></ol></nav>
    <p class="rotulo">De 7 a 13 de dezembro de 2026</p>
    <h1>Hora do Código 2026: <span class="marca">roteiros do 6º ao 9º ano</span></h1>
    <p class="linha-fina">Uma hora de programação para cada ano dos anos finais, com jogos gratuitos do site, uma folha para imprimir e a habilidade da BNCC Computação de cada etapa.</p>
    <p><a class="btn98" href="/hora-do-codigo/folha.html">Abrir a folha para imprimir</a> <a class="btn98 escuro" href="/hora-do-codigo/hora-do-codigo-2026-folha.pdf" download>Baixar a folha em PDF</a></p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="conversar">
        <h2 id="conversar">Hora do Código na escola toda</h2>
        <p>Para organizar a semana com várias turmas ou preparar os professores antes de dezembro, conte quantas turmas e professores são e o que a escola já tem de computadores.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Hora%20do%20C%C3%B3digo%20na%20escola." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Hora%20do%20C%C3%B3digo%20na%20escola">Enviar e-mail</a>
        <p>Para receber os materiais novos, siga o <a href="https://whatsapp.com/channel/0029VbE27754Y9ltvms5nG2g" target="_blank" rel="noopener">canal no WhatsApp</a>.</p>
    </section>
</article>'''
    head = cabeca('Hora do Código 2026: roteiros do 6º ao 9º ano | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('hora-do-codigo.html', 'ohtopico.com.br/hora-do-codigo', '/', conteudo, 'Pronto', 'hora-do-codigo')


ADVENTO_DIAS = [
    # (dia, tipo, título, texto, pergunta-resposta ou None, (link, nome da atividade))
    (1, 'Desafio', 'Números em binário',
     'O computador guarda tudo com apenas dois algarismos, 0 e 1. Cada posição vale o dobro da anterior, da direita para a esquerda: 1, 2, 4, 8, 16.',
     ('Quanto vale o número binário 10110?', '22. Somando as posições acesas: 16 + 4 + 2 = 22.'),
     ('/computacao-desplugada/cartoes-de-pontos-binario/', 'Cartões de pontos: números em binário')),
    (2, 'Desafio', 'Mensagem secreta',
     'Na cifra de César, cada letra é trocada pela que está algumas posições à frente no alfabeto. Com deslocamento 3, A vira D, B vira E, e assim por diante.',
     ('Decifre a palavra QDWDO, escrita com deslocamento 3.', 'NATAL. Basta voltar três letras em cada uma: Q vira N, D vira A, W vira T.'),
     ('/material-didatico/jogos/cifra.html', 'Jogo Cifra de César')),
    (3, 'Desafio', 'O algoritmo da árvore',
     'Um algoritmo é uma sequência de passos em uma ordem que funciona. Montar a árvore de Natal também tem um algoritmo.',
     ('Coloque em ordem: pendurar os enfeites, encaixar os galhos, colocar a estrela no topo, montar a base.',
      'Montar a base, encaixar os galhos, pendurar os enfeites e, por último, colocar a estrela no topo.'),
     ('/material-didatico/jogos/passo-a-passo.html', 'Jogo Passo a Passo')),
    (4, 'Desafio', 'O pisca-pisca',
     'Um pisca-pisca repete sempre o mesmo par de comandos: acender e apagar. A repetição deixa o programa mais curto.',
     ('Para piscar 12 vezes sem repetição são 24 comandos. Quantos comandos são necessários usando repetição?',
      'Três: "repita 12 vezes", "acender" e "apagar".'),
     ('/material-didatico/jogos/repete-repete.html', 'Jogo Repete, Repete')),
    (5, 'Atividade', 'Uma imagem feita de números',
     'Toda imagem na tela é uma grade de pontinhos, os pixels. Em uma imagem em preto e branco, cada pixel pode ser 0 (branco) ou 1 (preto).',
     ('Em uma grade de 5 por 5, como fica a linha do meio de uma árvore que ocupa as três casas centrais?', '01110: branco, três pretos e branco.'),
     ('/computacao-desplugada/imagem-feita-de-numeros/', 'Imagem feita de números')),
    (6, 'Atividade', 'O truque da paridade',
     'Quando um dado viaja pela internet, um bit extra ajuda a descobrir se algo mudou no caminho. É o mesmo princípio de um truque de mágica que dá para fazer com cartões na sala.',
     None,
     ('/computacao-desplugada/truque-da-paridade/', 'O truque da paridade')),
    (7, 'Atividade', 'Começa a Hora do Código',
     'De 7 a 13 de dezembro acontece a Semana da Educação em Computação, quando muitas escolas fazem uma hora de programação com a turma inteira.',
     None,
     ('/hora-do-codigo/', 'Roteiros da Hora do Código')),
    (8, 'Desafio', 'Quantas senhas existem?',
     'Cada dígito de uma senha numérica pode ser qualquer algarismo de 0 a 9. Quanto mais dígitos, mais difícil adivinhar.',
     ('Quantas senhas diferentes de 4 dígitos existem?', '10.000, de 0000 a 9999 (10 × 10 × 10 × 10).'),
     ('/computacao-desplugada/senhas-e-combinacoes/', 'Quantas senhas existem?')),
    (9, 'Curiosidade', 'Grace Hopper e o bug',
     'Grace Hopper nasceu em 9 de dezembro de 1906. Ela criou um dos primeiros compiladores e ajudou a popularizar a palavra bug: em 1947, a equipe dela encontrou uma mariposa presa dentro do computador Mark II e colou o inseto no caderno de registro.',
     None,
     ('/material-didatico/jogos/python.html', 'Horta em Python')),
    (10, 'Curiosidade', 'Ada Lovelace',
     'Ada Lovelace nasceu em 10 de dezembro de 1815. Ela escreveu o que é considerado o primeiro programa de computador, para uma máquina que nem chegou a ser construída: a Máquina Analítica de Charles Babbage.',
     ('Ada imaginou que a máquina poderia fazer mais do que contas. O que ela sugeriu?', 'Que a máquina poderia compor música, se as notas fossem representadas por símbolos.'),
     ('/material-didatico/jogos/robo.html', 'Robô Coletor')),
    (11, 'Desafio', 'Adivinhe o número',
     'Na busca binária, cada pergunta corta as possibilidades pela metade. É assim que um computador encontra um nome em uma lista enorme.',
     ('Pensei em um número de 1 a 100. Quantas perguntas do tipo "é maior que...?" bastam para descobrir?', 'Sete. Cada resposta corta pela metade: 100, 50, 25, 13, 7, 4, 2, 1.'),
     ('/material-didatico/jogos/busca-binaria.html', 'Jogo Estante da Busca Binária')),
    (12, 'Desafio', 'Se, então, senão',
     'Programas tomam decisões com condições: se algo for verdade, faça isto; senão, faça aquilo.',
     ('Complete a regra do Papai Noel: se a casa tem chaminé, então ele desce pela chaminé; senão...', 'Senão, ele entra pela porta. Toda condição precisa de um caminho para o caso verdadeiro e outro para o falso.'),
     ('/material-didatico/jogos/se-entao-senao.html', 'Jogo Se, Então, Senão')),
    (13, 'Atividade', 'Rede de ordenação',
     'Computadores ordenam listas comparando dois itens de cada vez. Com giz no chão do pátio, a turma vira uma rede de ordenação e descobre como isso funciona.',
     ('Para colocar 3 presentes em ordem de tamanho, comparando dois de cada vez, quantas comparações bastam no pior caso?', 'Três comparações.'),
     ('/computacao-desplugada/rede-de-ordenacao/', 'Rede de ordenação no pátio')),
    (14, 'Desafio', 'A rota do trenó',
     'Aplicativos de mapa calculam o caminho mais curto entre dois pontos somando as distâncias dos trechos e comparando as opções.',
     ('Da casa A até a casa C dá para ir direto (9 km) ou passando pela casa B (A até B 3 km, B até C 4 km). Qual caminho é mais curto?', 'Passando por B: 3 + 4 = 7 km, menos que os 9 km do caminho direto.'),
     ('/material-didatico/jogos/rotas.html', 'Jogo Rota Mais Curta')),
    (15, 'Desafio', 'Mapa com poucas cores',
     'Pintar um mapa sem que dois vizinhos tenham a mesma cor é um problema clássico da computação, estudado com grafos.',
     ('Qual é o menor número de cores que sempre basta para pintar qualquer mapa desenhado no papel?', 'Quatro. É o Teorema das Quatro Cores, provado em 1976 com a ajuda de um computador.'),
     ('/computacao-desplugada/mapa-para-colorir-grafos/', 'Mapa para colorir com poucas cores')),
    (16, 'Atividade', 'Golpes de fim de ano',
     'Dezembro é época de promoções, e também de mensagens falsas com preços bons demais, links de rastreio de entrega e sorteios que pedem dados pessoais.',
     ('Qual é o primeiro cuidado antes de clicar em um link de promoção recebido por mensagem?', 'Desconfiar e conferir pelo site ou aplicativo oficial da loja, digitando o endereço, sem clicar no link recebido.'),
     ('/material-didatico/jogos/golpe.html', 'Jogo Golpe ou Seguro?')),
    (17, 'Atividade', 'Boato em rede',
     'Uma notícia falsa se espalha depressa porque cada pessoa repassa para várias outras. Parar para checar antes de compartilhar quebra a corrente.',
     None,
     ('/material-didatico/jogos/boato.html', 'Jogo Boato em Rede')),
    (18, 'Desafio', 'Torre de Hanói',
     'Na Torre de Hanói, os discos passam de um pino para outro, um de cada vez, sem nunca colocar um disco grande sobre um menor. A solução usa recursão: resolver o problema menor primeiro.',
     ('Qual é o menor número de movimentos para passar uma torre de 3 discos?', 'Sete movimentos. Com n discos, são 2ⁿ − 1.'),
     ('/computacao-desplugada/torre-de-hanoi-recursao/', 'Torre de Hanói com discos de papel')),
    (19, 'Desafio', 'As cores do Natal na tela',
     'A tela forma todas as cores misturando luz vermelha, verde e azul (RGB). Cada uma vai de 0 a 255.',
     ('Que cor aparece com vermelho 255, verde 255 e azul 0?', 'Amarelo, a cor da estrela. Na luz, vermelho e verde juntos formam amarelo.'),
     ('/material-didatico/3d/cubo-rgb.html', 'Cubo das Cores RGB em 3D')),
    (20, 'Desafio', 'Do bit ao byte',
     'Um bit é um 0 ou um 1. Oito bits formam um byte, que é o espaço de uma letra simples em um texto.',
     ('Quantos bytes ocupa a palavra NATAL, uma letra por byte?', 'Cinco bytes, ou 40 bits.'),
     ('/material-didatico/jogos/vale-bits.html', 'Jogo Vale dos Bits')),
    (21, 'Curiosidade', 'Começa o verão',
     'Em 21 de dezembro começa o verão no Brasil e é o dia mais longo do ano no hemisfério sul. A previsão do tempo é feita por computadores que processam milhões de medições de temperatura, chuva e vento.',
     None,
     ('/material-didatico/jogos/meteorologista.html', 'Jogo Meteorologista de Dados')),
    (22, 'Atividade', 'Um chatbot de regras',
     'Antes da inteligência artificial que conversa, muitos chatbots funcionavam só com regras: se a pessoa escrever tal palavra, responda tal frase.',
     ('Que regra faria um chatbot responder "Boas festas!" quando alguém escrever "feliz natal"?', 'Se a mensagem contém "natal", então responda "Boas festas!".'),
     ('/material-didatico/jogos/chatbot.html', 'Jogo Chatbot de Regras')),
    (23, 'Curiosidade', 'A mensagem de fim de ano viaja em pedaços',
     'Quando você manda uma mensagem ou uma foto, ela é dividida em pacotes que podem seguir caminhos diferentes pela internet e são montados de novo na ordem certa quando chegam.',
     None,
     ('/material-didatico/jogos/pacotes.html', 'Jogo Correio de Pacotes')),
    (24, 'Presente', 'Um mundo inteiro para explorar',
     'Para fechar o calendário, o presente é o Mundo do site: uma vila para explorar, com missões de Computação e Matemática ligadas à BNCC, que funciona no navegador e no celular.',
     None,
     ('/mundo/', 'Mundo do site')),
]


def pagina_calendario_advento(cfg):
    site = cfg['site']
    url = f'{site}/calendario-advento/'
    titulo = 'Calendário do advento da computação 2026'
    descricao = ('Calendário do advento com 24 janelas de computação, de 1 a 24 de dezembro: um desafio, uma curiosidade '
                 'ou uma atividade por dia, com resposta e jogo gratuito do site.')
    imagem = f'{site}/calendario-advento/og-calendario-advento.jpg'
    alt = ('Card com o título Calendário do advento da computação, de 1 a 24 de dezembro de 2026, '
           'com a grade de 24 janelas numeradas ao lado.')
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'ItemList',
                '@id': url + '#dias',
                'name': 'Janelas do calendário do advento da computação',
                'itemListElement': [{'@type': 'ListItem', 'position': d, 'name': f'{d} de dezembro: {t}',
                                     'url': f'{url}#dia-{d}'} for d, _, t, *_ in ADVENTO_DIAS],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Calendário do advento', 'item': url},
                ],
            },
        ],
    })
    portas, dias = [], []
    for d, tipo, nome, texto, pr, (link, atividade) in ADVENTO_DIAS:
        portas.append(f'<li><button type="button" class="adv-porta adv-c{d % 6}" data-dia="{d}" aria-controls="dia-{d}">'
                      f'<span class="adv-num">{d}</span><span class="adv-estado">dezembro</span></button></li>')
        pergunta = ''
        if pr:
            pergunta = (f'\n        <p class="adv-pergunta"><strong>{esc(pr[0])}</strong></p>'
                        f'\n        <details class="adv-resposta"><summary>Ver a resposta</summary><p>{esc(pr[1])}</p></details>')
        dias.append(f'''    <article class="adv-dia" id="dia-{d}">
        <p class="rotulo">{d} de dezembro · {tipo}</p>
        <h3>{esc(nome)}</h3>
        <p>{esc(texto)}</p>{pergunta}
        <p><a class="btn98" href="{link}">Continuar em: {esc(atividade)}</a></p>
    </article>''')
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Calendário do advento</li></ol></nav>
    <p class="rotulo">De 1 a 24 de dezembro de 2026</p>
    <h1>Calendário do advento <span class="marca">da computação</span></h1>
    <p class="linha-fina">Uma janela por dia até a véspera de Natal. Cada uma traz um desafio, uma curiosidade ou uma atividade de computação, com resposta e um jogo gratuito do site para continuar.</p>
    <div class="artigo">
<p>As janelas abrem no dia certo, pelo horário de Brasília. As dos dias que já passaram ficam abertas, então dá para recuperar o que ficou para trás. Para usar com a turma, projete a página e abra a janela do dia no começo da aula: o desafio leva poucos minutos e a resposta fica escondida até alguém clicar.</p>
    </div>
    <ol class="adv-grade" aria-label="Janelas do calendário">
        {''.join(portas)}
    </ol>
    <p class="adv-dica" id="adv-dica" aria-live="polite"></p>
    <p class="adv-planejar"><button type="button" class="btn98" id="adv-todas">Ver todas as janelas para planejar</button></p>
    <section class="adv-dias" id="adv-dias" aria-label="Conteúdo das janelas">
{chr(10).join(dias)}
    </section>
    <dialog class="adv-janela" id="adv-janela" aria-labelledby="adv-janela-titulo">
        <div id="adv-janela-corpo"></div>
        <p class="adv-nav"><button type="button" class="btn98" id="adv-anterior">Dia anterior</button> <button type="button" class="btn98" id="adv-proximo">Próximo dia</button> <button type="button" class="btn98 escuro" id="adv-fechar">Fechar</button></p>
    </dialog>
    <section class="chamada" aria-labelledby="receber">
        <h2 id="receber">Para receber a janela do dia</h2>
        <p>A janela de cada dia também aparece no canal no WhatsApp, junto com os materiais novos do site.</p>
        <a class="btn98" href="https://whatsapp.com/channel/0029VbE27754Y9ltvms5nG2g" target="_blank" rel="noopener">Seguir o canal no WhatsApp</a>
        <a class="btn98 escuro" href="/hora-do-codigo/">Roteiros da Hora do Código</a>
    </section>
</article>
<style>
.adv-grade {{ display: grid; gap: 10px; grid-template-columns: repeat(6, 1fr); list-style: none; margin: 22px 0 8px; padding: 0; }}
.adv-grade li {{ margin: 0; padding: 0; }}
.adv-porta {{ align-items: center; aspect-ratio: 1; background: var(--c); border: 1.5px solid var(--ink); border-radius: 14px; color: #111; cursor: pointer; display: flex; flex-direction: column; font: inherit; justify-content: center; padding: 4px; position: relative; transition: transform .15s; width: 100%; }}
.adv-porta:hover, .adv-porta:focus-visible {{ transform: translateY(-2px); }}
.adv-porta:focus-visible {{ outline: 3px solid var(--accent); outline-offset: 2px; }}
.adv-num {{ font: 800 clamp(22px, 4vw, 34px)/1 var(--display); }}
.adv-estado {{ font-size: 11px; letter-spacing: .06em; margin-top: 4px; text-transform: uppercase; }}
.adv-c0 {{ --c: #fff36b; }} .adv-c1 {{ --c: #b9e6c6; }} .adv-c2 {{ --c: #fbd3d8; }}
.adv-c3 {{ --c: #cfe3ff; }} .adv-c4 {{ --c: #ffe0b8; }} .adv-c5 {{ --c: #e3d7ff; }}
.adv-porta.trancada {{ background: repeating-linear-gradient(135deg, var(--paper-2) 0 8px, var(--pill) 8px 16px); color: var(--ink-3); cursor: default; }}
.adv-porta.trancada .adv-num {{ opacity: .55; }}
.adv-porta.hoje {{ box-shadow: 0 0 0 3px var(--paper), 0 0 0 6px var(--red); }}
.adv-porta.aberta::after {{ background: var(--ink); border-radius: 50%; content: ""; height: 9px; position: absolute; right: 9px; top: 9px; width: 9px; }}
.adv-dica {{ color: var(--ink-2); font-size: 14px; min-height: 1.4em; }}
.adv-planejar {{ margin: 0 0 8px; }}
.adv-dias.js .adv-dia {{ display: none; }}
.adv-dias.js.todas .adv-dia {{ display: block; }}
.adv-dia {{ border-top: 1.5px solid var(--line); padding: 14px 0 4px; }}
.adv-dia h3 {{ font: 700 22px/1.25 var(--display); margin: 0 0 8px; }}
.adv-resposta {{ background: var(--mark-soft); border-radius: 12px; margin: 0 0 14px; padding: 10px 14px; }}
.adv-resposta summary {{ cursor: pointer; font-weight: 600; }}
.adv-resposta p {{ margin: 8px 0 0; }}
.adv-janela {{ background: var(--paper); border: 1.5px solid var(--ink); border-radius: 22px; color: var(--ink); max-width: min(560px, 92vw); padding: 22px 24px; }}
.adv-janela::backdrop {{ background: rgba(0, 0, 0, .45); }}
.adv-janela .adv-dia {{ border: 0; display: block; padding: 0; }}
.adv-nav {{ border-top: 1.5px solid var(--line); margin: 14px 0 0; padding-top: 14px; }}
.adv-nav button[disabled] {{ opacity: .4; pointer-events: none; }}
@media (max-width: 720px) {{ .adv-grade {{ grid-template-columns: repeat(4, 1fr); }} }}
@media (max-width: 420px) {{ .adv-grade {{ gap: 8px; grid-template-columns: repeat(3, 1fr); }} }}
@media (prefers-reduced-motion: reduce) {{ .adv-porta {{ transition: none; }} }}
</style>
<script>
(function () {{
    var ANO = 2026, MES = 12;
    var dias = document.getElementById('adv-dias'), janela = document.getElementById('adv-janela');
    var corpo = document.getElementById('adv-janela-corpo'), dica = document.getElementById('adv-dica');
    var todas = document.getElementById('adv-todas'), portas = document.querySelectorAll('.adv-porta');
    var chave = 'advento-' + ANO, abertas = {{}}, atual = 0, planejar = false;
    try {{ abertas = JSON.parse(localStorage.getItem(chave) || '{{}}'); }} catch (e) {{}}
    dias.classList.add('js');
    var p = new Intl.DateTimeFormat('en-CA', {{ timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }}).format(new Date()).split('-');
    var a = +p[0], m = +p[1], d = +p[2];
    var ultimo = (a > ANO) ? 24 : (a < ANO || m < MES) ? 0 : Math.min(d, 24);
    var hoje = (a === ANO && m === MES && d <= 24) ? d : 0;
    function liberado(n) {{ return planejar || n <= ultimo; }}
    function pintar() {{
        portas.forEach(function (b) {{
            var n = +b.dataset.dia, ok = liberado(n);
            b.classList.toggle('trancada', !ok);
            b.classList.toggle('hoje', n === hoje);
            b.classList.toggle('aberta', !!abertas[n]);
            b.setAttribute('aria-disabled', ok ? 'false' : 'true');
            b.querySelector('.adv-estado').textContent = n === hoje ? 'hoje' : ok ? (abertas[n] ? 'aberta' : 'abrir') : 'fechada';
            b.setAttribute('aria-label', n + ' de dezembro' + (ok ? (abertas[n] ? ', já aberta' : '') : ', abre no dia ' + n));
        }});
    }}
    function abrir(n) {{
        if (!liberado(n)) {{ dica.textContent = 'A janela ' + n + ' abre em ' + n + ' de dezembro.'; return; }}
        dica.textContent = '';
        atual = n;
        corpo.innerHTML = '';
        var c = document.getElementById('dia-' + n).cloneNode(true);
        c.removeAttribute('id');
        var h = c.querySelector('h3'); h.id = 'adv-janela-titulo';
        corpo.appendChild(c);
        document.getElementById('adv-anterior').disabled = n <= 1;
        document.getElementById('adv-proximo').disabled = !liberado(n + 1) || n >= 24;
        if (!janela.open) janela.showModal();
        abertas[n] = 1;
        try {{ localStorage.setItem(chave, JSON.stringify(abertas)); }} catch (e) {{}}
        if (window.gtag) gtag('event', 'advento_janela', {{ dia: n }});
        pintar();
    }}
    portas.forEach(function (b) {{ b.addEventListener('click', function () {{ abrir(+b.dataset.dia); }}); }});
    document.getElementById('adv-anterior').addEventListener('click', function () {{ abrir(atual - 1); }});
    document.getElementById('adv-proximo').addEventListener('click', function () {{ abrir(atual + 1); }});
    document.getElementById('adv-fechar').addEventListener('click', function () {{ janela.close(); }});
    janela.addEventListener('click', function (e) {{ if (e.target === janela) janela.close(); }});
    janela.addEventListener('close', function () {{ var b = document.querySelector('.adv-porta[data-dia="' + atual + '"]'); if (b) b.focus(); }});
    todas.addEventListener('click', function () {{
        planejar = !planejar;
        dias.classList.toggle('todas', planejar);
        todas.textContent = planejar ? 'Voltar ao calendário do dia' : 'Ver todas as janelas para planejar';
        pintar();
        if (planejar) dias.scrollIntoView({{ behavior: 'smooth' }});
    }});
    if (ultimo >= 24 && a >= ANO) todas.parentNode.hidden = true;
    pintar();
    var alvo = /^#dia-(\\d+)$/.exec(location.hash);
    if (alvo) abrir(+alvo[1]);
}})();
</script>'''
    head = cabeca(f'{titulo} | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('calendario-advento.html', 'ohtopico.com.br/calendario-advento', '/', conteudo, 'Pronto', 'calendario-advento')


MUNDO_PROF_IMAGEM = 'mundo/og-mundo.jpg'


def pagina_mundo_professores(cfg):
    site = cfg['site']
    url = f'{site}/mundo/professores/'
    corpo = (AQUI / 'conteudo' / 'mundo-professores.html').read_text(encoding='utf-8').strip()
    titulo = 'Mundo do site para professores: BNCC Computação e IA em jogo'
    descricao = ('Jogo gratuito para as aulas de Computação da BNCC, do 6º ao 9º ano: vilas por ano, ranking da turma '
                 'e missões criadas pela professora, sem cadastro.')
    imagem = f'{site}/{MUNDO_PROF_IMAGEM}'
    alt = 'Vila isométrica do Mundo do site, com casas coloridas, moradores e o avatar do estudante.'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': imagem, 'width': 1200, 'height': 630},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'author': {'@id': AUTORA['@id']},
                'about': [{'@type': 'Thing', 'name': 'BNCC Computação'}, {'@type': 'Thing', 'name': 'IA para professores'},
                          {'@type': 'Thing', 'name': 'Computação nas escolas'}],
                'relatedLink': [f'{site}/mundo/', f'{site}/material-didatico/turma-mundo.html',
                                f'{site}/material-didatico/bncc/', f'{site}/ia-pra-prof/'],
            },
            {
                '@type': ['VideoGame', 'LearningResource'],
                '@id': f'{site}/mundo/#jogo',
                'name': 'Mundo do site',
                'url': f'{site}/mundo/',
                'image': imagem,
                'inLanguage': 'pt-BR',
                'isAccessibleForFree': True,
                'genre': 'Jogo educativo',
                'gamePlatform': 'Navegador',
                'applicationCategory': 'Game',
                'learningResourceType': 'Jogo educativo',
                'educationalLevel': 'Ensino Fundamental anos finais',
                'teaches': ['BNCC Computação', 'Pensamento computacional', 'Inteligência artificial', 'Cibersegurança'],
                'author': {'@id': AUTORA['@id']},
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Mundo do site', 'item': f'{site}/mundo/'},
                    {'@type': 'ListItem', 'position': 3, 'name': 'Para professores', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li><a href="/mundo/">Mundo do site</a></li><li aria-current="page">Para professores</li></ol></nav>
    <p class="rotulo">Para professores</p>
    <h1>Mundo do site: BNCC Computação e IA <span class="marca">em jogo</span></h1>
    <p class="linha-fina">Um jogo gratuito para as aulas de Computação do 6º ao 9º ano, com vilas por ano, ranking da turma e missões que a professora cria, sem cadastro e sem servidor.</p>
    <p><a class="btn98" href="/mundo/">Abrir o Mundo</a> <a class="btn98 escuro" href="/material-didatico/turma-mundo.html">Abrir o painel da turma</a> <a class="btn98 escuro" href="/mundo/professores/guia-mundo-professores.pdf" download>Baixar o guia em PDF</a></p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="conversar">
        <h2 id="conversar">Levar o Mundo para a sua escola</h2>
        <p>Se você quer usar o Mundo com várias turmas ou numa formação de professores, conte como é a sua escola e eu sugiro por onde começar.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20o%20Mundo%20do%20site%20nas%20aulas." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="/formacao-continuada/">Formação continuada em IA</a>
    </section>
</article>'''
    head = cabeca('Mundo para professores: BNCC Computação | Júlia Quoos', descricao, url, imagem, alt, 'website',
                  '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld)
    return head + '\n' + moldura('mundo-professores.html', 'ohtopico.com.br/mundo/professores', '/mundo/', conteudo, 'Pronto', 'mundo')


PROMPTS_IMAGEM = 'dia03-pacto.png'
# A biblioteca usa o visual da série pra Prof: o estilo do IA pra Prof (lido da própria página) + prompts-pra-prof.css
_IA_PRA_PROF = AQUI.parent.parent / 'ia-pra-prof' / 'index.html'


def capitulos(texto):
    """Lista (id, título, html) dos capítulos marcados com <!--CAPITULO id|Título-->; <!--PROMPTS--> vira ('PROMPTS', '', '')."""
    partes = re.split(r'<!--(CAPITULO [^>]*|PROMPTS)-->', texto)
    caps = []
    for marca, corpo in zip(partes[1::2], partes[2::2]):
        if marca == 'PROMPTS':
            caps.append(('PROMPTS', '', ''))
            continue
        cid, titulo = marca[len('CAPITULO '):].split('|')
        caps.append((cid.strip(), titulo.strip(), corpo.strip()))
    return caps


def pagina_prompts(cfg):
    site = cfg['site']
    url = f'{site}/prompts-para-professores/'
    bib = json.loads((AQUI / 'prompts.json').read_text(encoding='utf-8'))
    etapas, tipos = bib['etapas'], bib['tipos']
    total = sum(len(g['prompts']) for g in bib['grupos'])
    caps = capitulos((AQUI / 'conteudo' / 'biblioteca-prompts.html').read_text(encoding='utf-8'))
    perguntas = next(c for c in caps if c[0] == 'perguntas')[2]
    meio = [c[0] for c in caps].index('PROMPTS')
    antes, depois = caps[:meio], caps[meio + 1:]

    secoes, itens_ld, toc_disc = [], [], []
    for g in bib['grupos']:
        gid = slug_secao(g['disciplina'])
        figuras = []
        for pr in g['prompts']:
            etiquetas = (''.join(f'<li>{esc(etapas[e])}</li>' for e in pr['etapas'])
                         + f'<li class="tipo">{esc(tipos[pr["tipo"]])}</li>')
            figuras.append(f'      <figure class="prompt" id="{pr["id"]}" data-etapas="{" ".join(pr["etapas"])}" data-tipo="{pr["tipo"]}">\n'
                           f'        <figcaption>{esc(pr["titulo"])}</figcaption>\n'
                           f'        <p class="body">{esc(pr["texto"])}</p>\n'
                           f'        <ul class="tags" aria-label="Etapa e uso">{etiquetas}</ul>\n'
                           '      </figure>')
            itens_ld.append({
                '@type': 'ListItem', 'position': len(itens_ld) + 1,
                'item': {'@type': 'CreativeWork', '@id': f'{url}#{pr["id"]}', 'url': f'{url}#{pr["id"]}',
                         'name': f'{pr["titulo"]} ({g["disciplina"]})', 'text': pr['texto'],
                         'learningResourceType': 'Prompt de IA', 'about': g['disciplina'],
                         'educationalLevel': [etapas[e] for e in pr['etapas']],
                         'inLanguage': 'pt-BR', 'isAccessibleForFree': True},
            })
        n = len(g['prompts'])
        etapas_grupo = [nome for e, nome in etapas.items() if any(e in pr['etapas'] for pr in g['prompts'])]
        secoes.append(f'    <section class="chapter" id="{gid}" data-title="{esc(g["disciplina"])}" data-part="Disciplinas">\n'
                      '      <p class="part-label">Disciplinas</p>\n'
                      f'      <h2>{esc(g["disciplina"])}</h2>\n'
                      f'      <p class="kicker">{n} prompt{"s" if n > 1 else ""} · {esc(", ".join(etapas_grupo))}</p>\n'
                      '      <p class="filtro-aviso" role="status"></p>\n'
                      + '\n'.join(figuras) + '\n    </section>')
        toc_disc.append((gid, g['disciplina']))

    def capitulo(cid, titulo, corpo, parte):
        return (f'    <section class="chapter" id="{cid}" data-title="{esc(titulo)}" data-part="{parte}">\n'
                f'      <p class="part-label">{parte}</p>\n      <h2>{esc(titulo)}</h2>\n{corpo}\n    </section>')

    def toc_grupo(nome, itens):
        return (f'    <h2>{nome}</h2>\n    <ol>\n'
                + '\n'.join(f'      <li><a href="#/{cid}" data-ch="{cid}"><span class="dot"></span>{esc(t)}</a></li>' for cid, t in itens)
                + '\n    </ol>')

    busca = '''      <p>Procure por palavra em todas as disciplinas. Os filtros de etapa e de uso ficam em <strong>Personalizar prompts</strong>, no topo, e valem aqui também.</p>
      <div class="field"><label for="busca">Palavra-chave</label><input type="search" id="busca" placeholder="ex.: rubrica, frações, família" autocomplete="off"></div>
      <p><button type="button" class="btn-ghost" id="busca-limpar">Limpar busca</button></p>
      <p class="busca-status" id="busca-status" aria-live="polite"></p>
      <div id="busca-resultado"></div>'''
    mais = [('buscar', 'Buscar em todas', busca)] + depois
    capa = f'''    <section class="chapter" id="inicio" data-title="Capa">
      <div class="cover">
        <div class="stack" aria-hidden="true">PROMPTS<br>PRA<br>PROF</div>
        <h1 class="capa-titulo">Biblioteca de prompts para professores</h1>
        <p class="sub" style="text-transform:none;letter-spacing:0;font-family:var(--body);font-size:15px">{total} prompts de inteligência artificial prontos para copiar, organizados por disciplina e etapa de ensino: planejamento, atividades, avaliação, inclusão e comunicação com as famílias.</p>
        <p class="author">Júlia Roberta Quoos Alves<br><small style="color:var(--ink-3)">Professora de computação e formadora de professores em IA · RS</small></p>
        <div class="cover-cta">
          <a class="btn-primary" href="#/{antes[0][0]}" id="start-btn">Começar →</a>
          <a class="btn-ghost" href="#/buscar">Buscar um prompt</a>
        </div>
        <div class="parts">
          <a class="part-card" href="#/como-usar"><strong>Como usar</strong><span>Copiar, trocar o que está entre colchetes e revisar. E o que nunca vai no prompt (LGPD).</span></a>
          <a class="part-card" href="#/{toc_disc[0][0]}"><strong>Disciplinas</strong><span>{len(toc_disc)} capítulos, da Educação Infantil ao ensino médio, com inclusão e gestão.</span></a>
          <a class="part-card" href="#/buscar"><strong>Buscar</strong><span>Uma palavra procura em todas as disciplinas, com filtro por etapa e por uso.</span></a>
        </div>
        <p style="font-size:14px;color:var(--ink-2);margin-top:26px">Dica: use <strong>Personalizar prompts</strong> no topo para escolher a etapa e preencher tema, ano e componente uma vez só. Todos os prompts se ajustam sozinhos.</p>
        <p style="font-size:14px;color:var(--ink-2);margin-top:10px">Série pra Prof: <a href="../ia-pra-prof/" style="color:inherit">IA pra Prof</a> (inteligência artificial) · <a href="../tech-pra-prof/" style="color:inherit">Tech pra Prof</a> (ferramentas digitais) · <strong>Prompts pra Prof</strong></p>
      </div>
    </section>'''
    capitulos_html = '\n\n'.join([capa] + [capitulo(c, t, b, 'Início') for c, t, b in antes] + secoes
                                 + [capitulo(c, t, b, 'Mais') for c, t, b in mais])
    toc = '\n'.join([toc_grupo('Início', [('inicio', 'Capa')] + [(c, t) for c, t, _ in antes]),
                     toc_grupo('Disciplinas', toc_disc),
                     toc_grupo('Mais', [(c, t) for c, t, _ in mais])])
    opcoes = lambda pares: ''.join(f'<option value="{v}">{esc(n)}</option>' for v, n in pares)

    titulo = 'Biblioteca de prompts para professores'
    descricao = f'{total} prompts de IA prontos para professores, por disciplina e etapa de ensino, da Educação Infantil ao ensino médio, com orientações de LGPD.'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'CollectionPage',
                '@id': url + '#pagina',
                'url': url,
                'name': titulo,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'isAccessibleForFree': True,
                'keywords': ['prompts para professores', 'prompts de IA para professores', 'IA na educação',
                             'planejamento de aulas com IA', 'formação de professores em IA'],
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'author': AUTORA,
                'publisher': {'@id': AUTORA['@id']},
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{site}/blog/img/{PROMPTS_IMAGEM}', 'width': 1080, 'height': 1350},
                'mainEntity': {'@id': url + '#prompts'},
                'relatedLink': [f'{site}/ia-pra-prof/', f'{site}/formacao-continuada/', f'{site}/mentoria/',
                                f'{site}/blog/prompts-para-professores-planejar-aulas/'],
            },
            {
                '@type': 'ItemList',
                '@id': url + '#prompts',
                'name': titulo,
                'numberOfItems': total,
                'itemListElement': itens_ld,
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': q,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}}
                               for q, r in perguntas_frequentes('<h2>Perguntas frequentes</h2>' + perguntas)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Biblioteca de prompts', 'item': url},
                ],
            },
        ],
    })
    alt = 'Exemplo de prompt com cada parte da fórmula P.A.C.T.O. marcada em uma cor: papel, alvo, comando, tom e formato, observações.'
    estilo = re.search(r'<style>\n(.*?)</style>', _IA_PRA_PROF.read_text(encoding='utf-8'), re.S).group(1)
    estilo += '\n' + (AQUI / 'prompts-pra-prof.css').read_text(encoding='utf-8')
    script = (AQUI / 'prompts-pra-prof.js').read_text(encoding='utf-8')
    contador = ''
    if CONTEXTO['contador']:
        contador = (f'<script data-goatcounter="https://{CONTEXTO["contador"]}.goatcounter.com/count" '
                    'async src="//gc.zgo.at/count.js"></script>\n')
    icone = lambda d: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{d}</svg>'
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<title>{esc(titulo)} | Júlia Quoos</title>
<meta name="description" content="{esc(descricao)}">
<meta name="author" content="Júlia Roberta Quoos Alves">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="Júlia Quoos">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(titulo)} | Júlia Quoos">
<meta property="og:description" content="{esc(descricao)}">
<meta property="og:image" content="{site}/blog/img/{PROMPTS_IMAGEM}">
<meta property="og:image:alt" content="{esc(alt)}">
<meta name="twitter:card" content="summary_large_image">
{ld}
{SCRIPT_TOPO}
{FONTES}
<style>
{estilo}</style>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-Z7QDTBLC4K"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());

  gtag('config', 'G-Z7QDTBLC4K');
</script>
</head>
<body>

<header class="topbar">
  <button class="icon-btn" id="toc-btn" aria-controls="toc" aria-expanded="false">
    {icone('<path d="M4 6h16M4 12h16M4 18h16"/>')}
    <span class="lbl">Sumário</span>
  </button>
  <a class="icon-btn back-btn" href="../" aria-label="Voltar ao site ohtopico.com.br">
    {icone('<path d="M15 18l-6-6 6-6"/>')}
    <span class="lbl-site">Júlia Quoos</span>
  </a>
  <a class="brand" href="#/inicio">Prompts pra Prof</a>
  <div class="spacer"></div>
  <div class="progress-wrap" title="Capítulos vistos">
    <span class="pct-label" id="pct-label">0% visto</span>
    <div class="progress" role="progressbar" aria-label="Capítulos vistos" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span id="pbar"></span></div>
  </div>
  <button class="icon-btn" id="perso-btn" aria-controls="personalize" aria-expanded="false">
    {icone('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>')}
    <span class="lbl">Personalizar prompts</span>
  </button>
  <button class="icon-btn" id="theme-btn" aria-label="Alternar tema claro/escuro">
    {icone('<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/>')}
  </button>
</header>

<div class="scrim" id="scrim"></div>

<div class="layout">
  <nav class="toc" id="toc" aria-label="Sumário">
    <a class="toc-back" href="../">← Voltar ao ohtopico.com.br</a>
{toc}
  </nav>

  <main id="main">

{capitulos_html}

    <nav class="pager" id="pager" aria-label="Navegação entre capítulos"></nav>
    <p class="site-foot">Júlia Roberta Quoos Alves @2026 Prompts pra Prof · <a href="https://ohtopico.com.br/" style="color:inherit">ohtopico.com.br</a></p>
  </main>
</div>

<aside class="personalize" id="personalize" aria-label="Personalizar prompts">
  <button class="close" id="perso-close" aria-label="Fechar">×</button>
  <h2>Personalizar prompts</h2>
  <p>Escolha a etapa e o uso para ver só os prompts que servem para você. Os campos <span class="ph">[tema]</span>, <span class="ph">[ano]</span>, <span class="ph">[componente]</span> e <span class="ph">[idade]</span> são trocados em todos os prompts, aqui e no IA pra Prof. Nada sai do seu navegador.</p>
  <h3>Filtrar</h3>
  <div class="field"><label for="f-etapa">Etapa</label><select id="f-etapa" data-key="etapa"><option value="">Todas</option>{opcoes(etapas.items())}</select></div>
  <div class="field"><label for="f-tipo">Para quê</label><select id="f-tipo" data-key="tipo"><option value="">Tudo</option>{opcoes(tipos.items())}</select></div>
  <h3>Preencher</h3>
  <div class="field"><label for="v-tema">Tema</label><input id="v-tema" data-key="tema" placeholder="ex.: frações"></div>
  <div class="field"><label for="v-ano">Ano / turma</label><input id="v-ano" data-key="ano" placeholder="ex.: 6º ano do ensino fundamental"></div>
  <div class="field"><label for="v-componente">Componente curricular</label><input id="v-componente" data-key="componente" placeholder="ex.: Matemática"></div>
  <div class="field"><label for="v-idade">Idade dos alunos</label><input id="v-idade" data-key="idade" placeholder="ex.: 11 anos"></div>
  <div class="row">
    <button class="btn-ghost" id="perso-clear" style="min-height:40px;padding:8px 16px">Limpar</button>
    <button class="btn-primary" id="perso-done" style="min-height:40px;padding:8px 16px">Pronto</button>
  </div>
</aside>

<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
{script}</script>
{contador}<script src="/assistente/assistente.js?v={VERSAO_ASSISTENTE}" defer></script>
</body>
</html>
'''


QUIZ_DIR = 'quiz-pensamento-computacional'
# quiz.js e quiz.css ficam direto na pasta do quiz (não são gerados); a versão muda quando eles mudam
_QUIZ_ASSETS = AQUI.parent.parent / QUIZ_DIR / 'assets'
VERSAO_QUIZ = hashlib.md5(b''.join((_QUIZ_ASSETS / n).read_bytes() for n in ('quiz.js', 'quiz.css') if (_QUIZ_ASSETS / n).exists())).hexdigest()[:10]
QUIZ_TITULO = 'Quiz de pensamento computacional para professores'
# título da aba curto: com a assinatura, fica dentro dos 60 caracteres
QUIZ_TITULO_ABA = 'Quiz: pensamento computacional do professor'
QUIZ_IMAGEM_ALT = ('Capa do quiz de pensamento computacional para professores, de Júlia Roberta Quoos Alves: '
                   '12 perguntas sobre decomposição, reconhecimento de padrões, abstração e algoritmos.')


def quiz_dados():
    return json.loads((AQUI / 'quiz.json').read_text(encoding='utf-8'))


def pagina_quiz(cfg):
    site = cfg['site']
    url = f'{site}/{QUIZ_DIR}/'
    q = quiz_dados()
    pilares, perguntas = q['pilares'], q['perguntas']
    total = len(perguntas)
    letras = 'ABCD'
    blocos = []
    for n, p in enumerate(perguntas, 1):
        opcoes = ''.join(f'<li><label class="quiz-opcao"><input type="radio" name="{p["id"]}" value="{i}">'
                         f'<span class="quiz-letra" aria-hidden="true">{letras[i]}</span><span>{esc(o)}</span></label></li>'
                         for i, o in enumerate(p['opcoes']))
        blocos.append(f'''<fieldset class="quiz-q" id="{p['id']}" data-pilar="{p['pilar']}" data-certa="{p['certa']}">
<legend><span class="quiz-num">Pergunta {n} de {total}</span> {esc(p['enunciado'])}</legend>
<ul class="quiz-opcoes">{opcoes}</ul>
<div class="quiz-explica" role="status"><p class="quiz-veredito"></p><p><strong>Pilar: {esc(pilares[p['pilar']]['nome'])}.</strong> {esc(p['explica'])}</p></div>
</fieldset>''')
    pil_json = esc(json.dumps({k: v['nome'] for k, v in pilares.items()}, ensure_ascii=False))
    niv_json = esc(json.dumps(q['niveis'], ensure_ascii=False))
    quiz = f'''<section class="quiz" id="quiz" aria-labelledby="quiz-titulo" data-pilares="{pil_json}" data-niveis="{niv_json}">
<h2 id="quiz-titulo" class="sr-only">Quiz</h2>
<div class="quiz-capa" id="quiz-capa">
<ul class="quiz-fatos"><li><strong>{total}</strong> perguntas</li><li><strong>4</strong> pilares</li><li><strong>5</strong> minutos</li></ul>
<p>Situações reais de sala de aula e pequenos desafios. Depois de cada resposta, você vê a explicação. No fim, recebe o seu nível, o seu ponto forte e uma imagem para compartilhar no LinkedIn.</p>
<p class="quiz-miudo">Sem cadastro: as respostas ficam só no seu navegador.</p>
<button type="button" class="btn98 escuro quiz-grande" id="quiz-comecar">Começar o quiz</button>
</div>
<form class="quiz-form" id="quiz-form" aria-label="Perguntas do quiz">
<div class="quiz-barra" aria-hidden="true"><span id="quiz-barra"></span></div>
{chr(10).join(blocos)}
<div class="quiz-nav">
<button type="button" class="btn98" id="quiz-voltar">Anterior</button>
<p class="quiz-placar" id="quiz-placar" aria-live="polite"></p>
<button type="button" class="btn98 escuro" id="quiz-proxima" disabled>Próxima</button>
</div>
</form>
<section class="quiz-resultado" id="quiz-resultado" aria-labelledby="res-nivel" tabindex="-1" hidden></section>
</section>'''
    corpo = (AQUI / 'conteudo' / 'quiz-pensamento-computacional.html').read_text(encoding='utf-8').strip().replace('<!--QUIZ-->', quiz)
    descricao = 'Quiz gratuito de pensamento computacional para professores: 12 perguntas sobre decomposição, padrões, abstração e algoritmos, com resultado para compartilhar.'
    imagem = f'{site}/{QUIZ_DIR}/img/quiz-pensamento-computacional.png'
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Quiz',
                '@id': url + '#quiz',
                'url': url,
                'name': QUIZ_TITULO,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'isAccessibleForFree': True,
                'educationalLevel': 'Formação de professores',
                'learningResourceType': 'Quiz',
                'timeRequired': 'PT5M',
                'about': [{'@type': 'Thing', 'name': 'Pensamento computacional'}]
                         + [{'@type': 'Thing', 'name': v['nome'], 'description': v['resumo']} for v in pilares.values()],
                'educationalAlignment': {'@type': 'AlignmentObject', 'alignmentType': 'educationalSubject',
                                         'targetName': 'BNCC Computação: eixo Pensamento computacional'},
                'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
                'author': AUTORA,
                'publisher': {'@id': AUTORA['@id']},
                'image': imagem,
                'hasPart': [{'@type': 'Question', 'eduQuestionType': 'Multiple choice', 'name': p['enunciado'],
                             'acceptedAnswer': {'@type': 'Answer', 'text': p['opcoes'][p['certa']]},
                             'suggestedAnswer': [{'@type': 'Answer', 'text': o} for i, o in enumerate(p['opcoes']) if i != p['certa']]}
                            for p in perguntas],
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': pq,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for pq, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': 'Quiz de pensamento computacional', 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">Quiz de pensamento computacional</li></ol></nav>
    <p class="rotulo">Quiz para professores</p>
    <h1>Quiz de pensamento computacional para <span class="marca">professores</span></h1>
    <p class="linha-fina">Quanto você já usa decomposição, padrões, abstração e algoritmos no dia a dia da escola? Responda {total} perguntas curtas e descubra o seu nível.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="levar-escola">
        <h2 id="levar-escola">Levar o pensamento computacional para a sua escola</h2>
        <p>Na <a href="/formacao-continuada/">formação continuada de professores</a>, cada área planeja atividades de pensamento computacional e de IA com o material real da escola. Para um acompanhamento individual, há a <a href="/mentoria/">mentoria</a>.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Pensamento%20computacional%20na%20escola." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Pensamento%20computacional%20na%20escola">Enviar e-mail</a>
    </section>
</article>'''
    extra = ('<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld
             + f'\n<link rel="stylesheet" href="/{QUIZ_DIR}/assets/quiz.css?v={VERSAO_QUIZ}">')
    head = cabeca(QUIZ_TITULO_ABA + ' | Júlia Quoos', descricao, url, imagem, QUIZ_IMAGEM_ALT, 'website', extra)
    pagina = moldura('quiz.exe', f'ohtopico.com.br/{QUIZ_DIR}', '/', conteudo, f'Pronto · {total} perguntas', 'quiz')
    return head + '\n' + pagina.replace('</body>', f'<script src="/{QUIZ_DIR}/assets/quiz.js?v={VERSAO_QUIZ}" defer></script>\n</body>')


def paginas_resultado_quiz(cfg):
    """Uma página por nível, só para o LinkedIn mostrar a imagem do nível ao compartilhar (noindex)."""
    site = cfg['site']
    q = quiz_dados()
    paginas = {}
    for nv in q['niveis']:
        url = f'{site}/{QUIZ_DIR}/resultado/{nv["id"]}/'
        titulo = f'Meu nível no quiz de pensamento computacional: {nv["nome"]}'
        descricao = f'{nv["texto"]} Faça também o quiz gratuito para professores, com 12 perguntas e explicação em cada resposta.'
        alt = f'Resultado do quiz de pensamento computacional para professores: nível {nv["nome"]}.'
        conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li><a href="/{QUIZ_DIR}/">Quiz de pensamento computacional</a></li><li aria-current="page">{esc(nv['nome'])}</li></ol></nav>
    <p class="rotulo">Resultado do quiz</p>
    <h1>{esc(nv['nome'])}</h1>
    <p class="linha-fina">Este é um dos quatro níveis do quiz de pensamento computacional para professores.</p>
    <figure class="infografico"><img src="/{QUIZ_DIR}/img/resultado-{nv['id']}.png" width="1200" height="630" alt="{esc(alt)}" decoding="async"></figure>
    <div class="artigo">
<p>{esc(nv['texto'])}</p>
    </div>
    <section class="chamada" aria-labelledby="fazer-quiz">
        <h2 id="fazer-quiz">Qual é o seu nível?</h2>
        <p>São 12 perguntas sobre decomposição, reconhecimento de padrões, abstração e algoritmos, com a explicação de cada resposta. Leva cerca de cinco minutos.</p>
        <a class="btn98 escuro" href="/{QUIZ_DIR}/">Fazer o quiz</a>
    </section>
</article>'''
        extra = '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">'
        head = cabeca(titulo, descricao, url, f'{site}/{QUIZ_DIR}/img/resultado-{nv["id"]}.png', alt, 'website', extra,
                      robots='noindex, follow')
        paginas[f'{QUIZ_DIR}/resultado/{nv["id"]}'] = head + '\n' + moldura('quiz.exe', f'ohtopico.com.br/{QUIZ_DIR}/resultado', f'/{QUIZ_DIR}/',
                                                                           conteudo, 'Pronto', 'quiz')
    return paginas

TESTE_DIR = 'teste-proficiencia-informatica'
# teste.js e teste.css ficam direto na pasta do teste (não são gerados); o resto do visual vem do quiz.css do quiz
_TESTE_ASSETS = AQUI.parent.parent / TESTE_DIR / 'assets'
VERSAO_TESTE = hashlib.md5(b''.join((_TESTE_ASSETS / n).read_bytes() for n in ('teste.js', 'teste.css') if (_TESTE_ASSETS / n).exists())).hexdigest()[:10]
TESTE_TITULO = 'Teste de proficiência em informática'
TESTE_IMAGEM = f'{TESTE_DIR}/og-teste-proficiencia-informatica.jpg'
TESTE_IMAGEM_ALT = ('Capa do teste de proficiência em informática, gratuito: 24 perguntas sobre computador, arquivos, internet, '
                    'segurança, planilhas e lógica, com nível e indicação de materiais para estudar.')
DIFICULDADES = {1: 'Básica', 2: 'Média', 3: 'Difícil'}


def teste_dados():
    return json.loads((AQUI / 'teste-informatica.json').read_text(encoding='utf-8'))


def pagina_teste(cfg):
    site = cfg['site']
    url = f'{site}/{TESTE_DIR}/'
    t = teste_dados()
    areas, perguntas = t['areas'], t['perguntas']
    total = len(perguntas)
    letras = 'ABCD'
    blocos = []
    for n, p in enumerate(perguntas, 1):
        opcoes = ''.join(f'<li><label class="quiz-opcao"><input type="radio" name="{p["id"]}" value="{i}">'
                         f'<span class="quiz-letra" aria-hidden="true">{letras[i]}</span><span>{esc(o)}</span></label></li>'
                         for i, o in enumerate(p['opcoes']))
        area = areas[p['area']]
        blocos.append(f'''<fieldset class="quiz-q" id="{p['id']}" data-area="{p['area']}" data-certa="{p['certa']}">
<legend><span class="quiz-num">Pergunta {n} de {total} · {esc(area['nome'])} · {DIFICULDADES[p['dif']]}</span> {esc(p['enunciado'])}</legend>
<ul class="quiz-opcoes">{opcoes}</ul>
<div class="quiz-explica" role="status"><p class="quiz-veredito"></p><p>{esc(p['explica'])}</p></div>
</fieldset>''')
    areas_json = esc(json.dumps(areas, ensure_ascii=False))
    niv_json = esc(json.dumps(t['niveis'], ensure_ascii=False))
    teste = f'''<section class="quiz" id="quiz" aria-labelledby="quiz-titulo" data-areas="{areas_json}" data-niveis="{niv_json}">
<h2 id="quiz-titulo" class="sr-only">Teste</h2>
<div class="quiz-capa" id="quiz-capa">
<ul class="quiz-fatos"><li><strong>{total}</strong> perguntas</li><li><strong>{len(areas)}</strong> áreas</li><li><strong>4</strong> níveis</li><li><strong>10</strong> minutos</li></ul>
<p>Perguntas de múltipla escolha, das mais simples às mais difíceis. Depois de cada resposta, você vê a explicação. No fim, recebe o seu nível, os acertos em cada área e materiais do site para estudar o que ficou para trás.</p>
<p class="quiz-miudo">Sem cadastro: as respostas ficam só no seu navegador.</p>
<button type="button" class="btn98 escuro quiz-grande" id="quiz-comecar">Começar o teste</button>
</div>
<form class="quiz-form" id="quiz-form" aria-label="Perguntas do teste">
<div class="quiz-barra" aria-hidden="true"><span id="quiz-barra"></span></div>
{chr(10).join(blocos)}
<div class="quiz-nav">
<button type="button" class="btn98" id="quiz-voltar">Anterior</button>
<p class="quiz-placar" id="quiz-placar" aria-live="polite"></p>
<button type="button" class="btn98 escuro" id="quiz-proxima" disabled>Próxima</button>
</div>
</form>
<section class="quiz-resultado" id="quiz-resultado" aria-labelledby="res-nivel" tabindex="-1" hidden></section>
</section>'''
    corpo = (AQUI / 'conteudo' / f'{TESTE_DIR}.html').read_text(encoding='utf-8').strip().replace('<!--TESTE-->', teste)
    descricao = ('Teste de proficiência em informática gratuito: 24 perguntas sobre computador, arquivos, internet, segurança, '
                 'planilhas e lógica, com nível e o que estudar.')
    imagem = f'{site}/{TESTE_IMAGEM}'
    eixos = list(dict.fromkeys(a['eixo'] for a in areas.values()))
    ld = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Quiz',
                '@id': url + '#teste',
                'url': url,
                'name': TESTE_TITULO,
                'description': descricao,
                'inLanguage': 'pt-BR',
                'isAccessibleForFree': True,
                'educationalLevel': ['Ensino fundamental anos finais', 'Ensino médio', 'Formação de professores'],
                'learningResourceType': 'Quiz',
                'timeRequired': 'PT10M',
                'about': [{'@type': 'Thing', 'name': 'Informática básica'}]
                         + [{'@type': 'Thing', 'name': a['nome'], 'description': a['resumo']} for a in areas.values()],
                'educationalAlignment': [{'@type': 'AlignmentObject', 'alignmentType': 'educationalSubject',
                                          'targetName': f'BNCC Computação: eixo {e}'} for e in eixos],
                'author': AUTORA,
                'publisher': {'@id': AUTORA['@id']},
                'image': imagem,
                'hasPart': [{'@type': 'Question', 'eduQuestionType': 'Multiple choice', 'name': p['enunciado'],
                             'acceptedAnswer': {'@type': 'Answer', 'text': p['opcoes'][p['certa']]},
                             'suggestedAnswer': [{'@type': 'Answer', 'text': o} for i, o in enumerate(p['opcoes']) if i != p['certa']]}
                            for p in perguntas],
            },
            {
                '@type': 'FAQPage',
                '@id': url + '#perguntas',
                'mainEntity': [{'@type': 'Question', 'name': pq,
                                'acceptedAnswer': {'@type': 'Answer', 'text': r}} for pq, r in perguntas_frequentes(corpo)],
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{site}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': TESTE_TITULO, 'item': url},
                ],
            },
        ],
    })
    conteudo = f'''<article class="texto">
    <nav class="trilha" aria-label="Você está em"><ol><li><a href="/">Início</a></li><li aria-current="page">{TESTE_TITULO}</li></ol></nav>
    <p class="rotulo">Teste gratuito · estudantes e professores</p>
    <h1>Teste de proficiência em <span class="marca">informática</span></h1>
    <p class="linha-fina">Qual é o seu nível em informática? Responda {total} perguntas sobre computador, arquivos, internet, segurança, planilhas e lógica e descubra o que estudar a seguir.</p>
    <div class="artigo">
{corpo}
    </div>
    <section class="chamada" aria-labelledby="levar-escola">
        <h2 id="levar-escola">Levar Computação para a sua escola</h2>
        <p>O <a href="/material-didatico/">material didático</a> tem jogos, fichas e planos de aula da BNCC Computação do 6º ao 9º ano. Para a equipe, há a <a href="/formacao-continuada/">formação continuada de professores</a> e a <a href="/mentoria/">mentoria</a>.</p>
        <a class="btn98" href="https://wa.me/5551999222234?text=Ol%C3%A1%2C%20J%C3%BAlia%21%20Vim%20pelo%20site%20e%20quero%20conversar%20sobre%3A%20Teste%20de%20inform%C3%A1tica%20na%20escola." target="_blank" rel="noopener">Conversar no WhatsApp</a>
        <a class="btn98 escuro" href="mailto:contato@ohtopico.com.br?subject=Teste%20de%20inform%C3%A1tica%20na%20escola">Enviar e-mail</a>
    </section>
</article>'''
    extra = ('<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' + ld
             + f'\n<link rel="stylesheet" href="/{QUIZ_DIR}/assets/quiz.css?v={VERSAO_QUIZ}">'
             + f'\n<link rel="stylesheet" href="/{TESTE_DIR}/assets/teste.css?v={VERSAO_TESTE}">')
    head = cabeca(TESTE_TITULO + ' | Júlia Quoos', descricao, url, imagem, TESTE_IMAGEM_ALT, 'website', extra)
    pagina = moldura('teste.exe', f'ohtopico.com.br/{TESTE_DIR}', '/', conteudo, f'Pronto · {total} perguntas', 'teste')
    return head + '\n' + pagina.replace('</body>', f'<script src="/{TESTE_DIR}/assets/teste.js?v={VERSAO_TESTE}" defer></script>\n</body>')


def pagina_movida(cfg, para):
    """Post que foi juntado a outra página: o endereço antigo continua funcionando e manda para o novo."""
    canonico = cfg['site'] + para.split('#')[0]
    return f'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<title>Página movida | Júlia Quoos</title><meta name="robots" content="noindex">
<link rel="canonical" href="{canonico}">
<meta http-equiv="refresh" content="0; url={para}">
<script>location.replace('{para}');</script></head>
<body style="font-family:system-ui,sans-serif;padding:24px">Esta página mudou de endereço: <a href="{para}">continuar</a>.</body></html>
'''


def feed(cfg, publicados):
    site = cfg['site']
    itens = ''.join(f'''
  <item>
    <title>{esc(p["titulo"])}</title>
    <link>{site}/blog/{p["slug"]}/</link>
    <guid>{site}/blog/{p["slug"]}/</guid>
    <pubDate>{date.fromisoformat(p["data"]).strftime("%a, %d %b %Y")} 09:00:00 -0300</pubDate>
    <description>{esc(p["descricao"])}</description>
  </item>''' for p in reversed(publicados))
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>Blog de Júlia Roberta Quoos Alves</title>
  <link>{site}/blog/</link>
  <description>Formação de professores em IA, na prática.</description>
  <language>pt-BR</language>{itens}
</channel>
</rss>
'''


def lastmod_atual(xml, url):
    m = re.search(rf'<loc>{re.escape(url)}</loc><lastmod>([\d-]+)</lastmod>', xml)
    return m.group(1) if m else None


def atualizar_sitemap(site_dir, cfg, publicados, mentoria_pronta, hoje, mudaram):
    """hoje: data da publicação (lastmod no futuro faz o Google desconfiar do sitemap).
    mudaram: páginas fixas ('mentoria', 'formacao-continuada', 'formacao-tecnologias-educacionais', 'para-escolas', 'prompts-para-professores', 'computacao-na-escola', 'lei-do-celular-nas-escolas', 'assistencia-por-voz', QUIZ_DIR, TESTE_DIR) cujo HTML mudou nesta execução;
    as outras mantêm o lastmod que já estava no sitemap."""
    caminho = site_dir / 'sitemap.xml'
    xml = caminho.read_text(encoding='utf-8')
    linhas = [f'  <url><loc>{cfg["site"]}/blog/</loc><lastmod>{min(max(p["data"] for p in publicados), hoje)}</lastmod></url>']
    for sec in secoes_do_blog(publicados):
        ultimo = max(p['data'] for p in publicados if p['secao'] == sec)
        linhas.append(f'  <url><loc>{cfg["site"]}/blog/categoria/{slug_secao(sec)}/</loc><lastmod>{min(ultimo, hoje)}</lastmod></url>')
    linhas += [f'  <url><loc>{cfg["site"]}/blog/{p["slug"]}/</loc><lastmod>{min(p.get("atualizado", p["data"]), hoje)}</lastmod></url>' for p in publicados]
    fixas = (['mentoria'] if mentoria_pronta else []) + ['formacao-e-mentoria', 'formacao-continuada', 'formacao-tecnologias-educacionais', 'para-escolas', 'formacao-para-redes', 'apoie', 'privacidade', 'hora-do-codigo', 'calendario-advento', 'mundo/professores', 'prompts-para-professores', 'computacao-na-escola', 'guia-computacao-bncc', 'lei-do-celular-nas-escolas', 'material-adaptado', 'matematica-adaptada', 'assistencia-por-voz', QUIZ_DIR, TESTE_DIR]
    for pagina in fixas:
        url = f'{cfg["site"]}/{pagina}/'
        lastmod = hoje if pagina in mudaram else (lastmod_atual(xml, url) or hoje)
        linhas.append(f'  <url><loc>{url}</loc><lastmod>{lastmod}</lastmod></url>')
    bloco = '  <!-- blog: início (gerado por gerar.py) -->\n' + '\n'.join(linhas) + '\n  <!-- blog: fim -->'
    if '<!-- blog: início' in xml:
        xml = re.sub(r'  <!-- blog: início.*?<!-- blog: fim -->', bloco, xml, flags=re.S)
    else:
        xml = xml.replace('</urlset>', bloco + '\n</urlset>')
    caminho.write_text(xml, encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True, type=Path)
    ap.add_argument('--imagens', required=True, type=Path, nargs='+', help='pastas onde procurar as imagens, em ordem')
    ap.add_argument('--slides', type=Path, help='pasta com os PDFs de slides dos posts')
    ap.add_argument('--ate', help='publica só posts com data até este dia (AAAA-MM-DD)')
    ap.add_argument('--sitemap', action='store_true', help='atualiza o bloco do blog no sitemap.xml')
    a = ap.parse_args()

    cfg = json.loads((AQUI / 'posts.json').read_text(encoding='utf-8'))
    posts = sorted(cfg['posts'], key=lambda p: p['data'])
    publicados = [p for p in posts if not a.ate or p['data'] <= a.ate]
    agendados = [p for p in posts if p not in publicados]
    hoje = a.ate or date.today().isoformat()
    CONTEXTO['posts'] = publicados
    CONTEXTO['contador'] = cfg.get('contador')
    CONTEXTO['agendados'] = agendados

    blog = a.site / 'blog'
    (blog / 'assets').mkdir(parents=True, exist_ok=True)
    (blog / 'img').mkdir(exist_ok=True)
    shutil.copy(AQUI / 'blog.css', blog / 'assets' / 'blog.css')
    shutil.copy(AQUI / 'blog.js', blog / 'assets' / 'blog.js')

    # Posts agendados: nada deles pode ficar no site antes da data
    imagens_do = lambda p: [p['imagem']] + [e['imagem'] for e in p.get('imagens_extra', [])]
    fixas = ['dia07-mentoria.png', FORMACAO_IMAGEM, DIAGNOSTICO_IMAGEM, PROMPTS_IMAGEM]
    em_uso = {i for p in publicados for i in imagens_do(p)} | set(fixas)
    for p in agendados:
        shutil.rmtree(blog / p['slug'], ignore_errors=True)
        for img in imagens_do(p):
            if img not in em_uso:
                (blog / 'img' / img).unlink(missing_ok=True)
                (blog / 'img' / (Path(img).stem + '-mini.webp')).unlink(missing_ok=True)
        if p.get('slides'):
            (blog / 'slides' / p['slides']['pdf']).unlink(missing_ok=True)

    dims = {}
    for nome in dict.fromkeys([i for p in publicados for i in imagens_do(p)] + fixas):
        origem = next((d / nome for d in a.imagens if (d / nome).exists()), None)
        if origem is None:
            raise SystemExit(f'Imagem não encontrada: {nome}')
        destino, mini = blog / 'img' / nome, blog / 'img' / (Path(nome).stem + '-mini.webp')
        # Só refaz a miniatura quando a imagem muda (o WEBP não sai igual byte a byte em toda versão do Pillow)
        mudou = not destino.exists() or destino.read_bytes() != origem.read_bytes()
        if mudou:
            shutil.copy(origem, destino)
        with Image.open(origem) as im:
            dims[nome] = im.size
            refazer = mudou or not mini.exists()
            if not refazer:
                with Image.open(mini) as m:
                    refazer = m.width != MINI_LARGURA
            if refazer:
                im.convert('RGB').resize((MINI_LARGURA, round(MINI_LARGURA * im.size[1] / im.size[0])), Image.LANCZOS).save(mini, 'WEBP', quality=80)

    tamanhos = {}
    for p in publicados:
        if p.get('slides'):
            if not a.slides:
                raise SystemExit(f'{p["slug"]} tem slides: informe --slides')
            (blog / 'slides').mkdir(exist_ok=True)
            pdf = a.slides / p['slides']['pdf']
            shutil.copy(pdf, blog / 'slides' / pdf.name)
            tamanhos[pdf.name] = pdf.stat().st_size

    for i, p in enumerate(publicados):
        ant = publicados[i - 1] if i > 0 else None
        prox = publicados[i + 1] if i + 1 < len(publicados) else None
        destino = blog / p['slug']
        destino.mkdir(exist_ok=True)
        (destino / 'index.html').write_text(pagina_post(cfg, p, ant, prox, dims, tamanhos), encoding='utf-8')

    for m in cfg.get('movidos', []):
        destino = blog / m['slug']
        destino.mkdir(exist_ok=True)
        (destino / 'index.html').write_text(pagina_movida(cfg, m['para']), encoding='utf-8')

    # Índice paginado: refaz /blog/pagina/ e /blog/categoria/ do zero (some página que deixou de existir)
    for slug in ('pagina', 'categoria'):
        if any(p['slug'] == slug for p in posts):
            raise SystemExit(f'O slug "{slug}" é reservado para o índice do blog')
        shutil.rmtree(blog / slug, ignore_errors=True)
    for caminho, texto in paginas_indice(cfg, publicados).items():
        destino = blog / caminho / 'index.html'
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding='utf-8')
    (blog / 'feed.xml').write_text(feed(cfg, publicados), encoding='utf-8')

    mentoria, pendente = pagina_mentoria(cfg, dims)
    mudaram = set()
    for pagina, texto in (('mentoria', mentoria), ('formacao-e-mentoria', pagina_ofertas(cfg)),
                          ('formacao-continuada', pagina_formacao(cfg, dims)),
                          ('formacao-tecnologias-educacionais', pagina_tecnologias(cfg)),
                          ('para-escolas', pagina_para_escolas(cfg)),
                          ('formacao-para-redes', pagina_formacao_redes(cfg)), ('apoie', pagina_apoie(cfg)),
                          ('privacidade', pagina_privacidade(cfg)),
                          ('hora-do-codigo', pagina_hora_codigo(cfg)),
                          ('calendario-advento', pagina_calendario_advento(cfg)),
                          ('mundo/professores', pagina_mundo_professores(cfg)),
                          ('prompts-para-professores', pagina_prompts(cfg)),
                          ('computacao-na-escola', pagina_computacao(cfg)),
                          ('guia-computacao-bncc', pagina_guia_bncc(cfg)),
                          ('lei-do-celular-nas-escolas', pagina_lei_celular(cfg)),
                          ('matematica-adaptada', pagina_matematica_adaptada(cfg)),
                          ('assistencia-por-voz', pagina_assistencia(cfg)), (QUIZ_DIR, pagina_quiz(cfg)),
                          (TESTE_DIR, pagina_teste(cfg)),
                          *paginas_resultado_quiz(cfg).items()):
        caminho = a.site / pagina / 'index.html'
        caminho.parent.mkdir(parents=True, exist_ok=True)
        if not caminho.exists() or caminho.read_text(encoding='utf-8') != texto:
            caminho.write_text(texto, encoding='utf-8')
            mudaram.add(pagina)

    if a.sitemap:
        atualizar_sitemap(a.site, cfg, publicados, not pendente, hoje, mudaram)

    print(f'{len(publicados)} posts gerados em {blog}; {len(agendados)} agendados')
    if pendente:
        print('Mentoria: há trechos [pendentes]; a página saiu com noindex e fora do sitemap.')


if __name__ == '__main__':
    main()
