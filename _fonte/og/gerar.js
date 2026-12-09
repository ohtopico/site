/* Gera as imagens de compartilhamento (og:image, 1200 × 630) no mesmo visual da janela de navegador
   usada no material didático. Quando a página tem algo para mostrar (um jogo, um simulador), a imagem
   leva uma captura de tela de verdade dela; assim a prévia no WhatsApp e no LinkedIn mostra o conteúdo.

     node _fonte/og/gerar.js            gera todas as imagens da lista IMAGENS
     node _fonte/og/gerar.js og-site    gera só as que têm "og-site" no nome do arquivo
     node _fonte/og/gerar.js --pinterest [pasta]   gera os pins verticais (1000 × 1500) da lista PINS em
                                        _fonte/og/pinterest/ (ou na pasta indicada); não vão para o site

   Precisa do pacote playwright (ou playwright-core com o Chrome instalado). Rode na raiz do site. */
const fs = require('fs');
const path = require('path');
const http = require('http');

const RAIZ = path.resolve(__dirname, '..', '..');

/* janela: texto da barra; faixa: selo acima do título; t1/t2: título (t2 vem marcado de amarelo);
   sub: frase abaixo; pills: até 3 etiquetas; url: rodapé; capturas: páginas que aparecem à direita */
const IMAGENS = [
  { arq: 'img/og-site.jpg', janela: 'ohtopico.com.br', faixa: 'Gratuito · para professores e estudantes', t1: 'IA, Computação', t2: 'e Matemática',
    sub: 'Formação de professores em IA, jogos, Laboratório 3D e simuladores',
    pills: ['Formação em IA', 'Jogos e 3D', 'BNCC 6º ao 9º ano'], url: 'ohtopico.com.br',
    capturas: ['/material-didatico/3d/cubo-rgb.html', '/material-didatico/jogos/robo.html', '/simuladores/rede-neural.html', '/ia-pra-prof/'] },
  { arq: 'material-didatico/assets/og-planos.jpg', janela: 'planos-de-aula.html', faixa: 'BNCC · 6º ao 9º ano', t1: 'Planos', t2: 'de aula',
    sub: 'Objetivos, etapas, avaliação e acessibilidade, prontos para imprimir', pills: ['Computação', 'Matemática', 'Metodologias ativas'],
    url: 'ohtopico.com.br/material-didatico', capturas: ['/material-didatico/planos/algoritmos-papel-ao-robo/'] },
  { arq: 'material-didatico/assets/og-fichas.jpg', janela: 'fichas.html', faixa: 'BNCC · 6º ao 9º ano', t1: 'Fichas para', t2: 'imprimir',
    sub: 'Atividades no papel, com gabarito e orientações para o professor', pills: ['Computação desplugada', 'Matemática', 'Gabarito'],
    url: 'ohtopico.com.br/material-didatico', capturas: ['/material-didatico/fichas/programando-colega-robo/'] },
  { arq: 'material-didatico/assets/og-listas.jpg', janela: 'listas.html', faixa: 'BNCC · 6º ao 9º ano', t1: 'Listas de', t2: 'exercícios',
    sub: 'Questões por habilidade, para resolver na tela ou imprimir, com gabarito', pills: ['Múltipla escolha', 'Verdadeiro ou falso', 'Dissertativas'],
    url: 'ohtopico.com.br/material-didatico', capturas: ['/material-didatico/listas/linguagem-programacao-6-ano/'] },
  { arq: 'material-didatico/assets/og-bncc.jpg', janela: 'bncc.html', faixa: 'Habilidade por habilidade', t1: 'BNCC', t2: 'na prática',
    sub: 'Plano de aula, slides, jogos, fichas e listas para cada habilidade', pills: ['Computação', 'Matemática', '6º ao 9º ano'],
    url: 'ohtopico.com.br/material-didatico', capturas: ['/material-didatico/bncc/ef06co02/'] },
  { arq: 'material-didatico/assets/og-laboratorio-3d.jpg', janela: 'laboratorio-3d.html', faixa: 'Gire, aproxime, experimente', t1: 'Laboratório', t2: '3D',
    sub: 'Matemática e Computação em cenas 3D que funcionam no navegador', pills: ['Material Dourado', 'Cubo RGB', 'Rede neural'],
    url: 'ohtopico.com.br/material-didatico', capturas: ['/material-didatico/3d/cubo-rgb.html'] },
  { arq: 'para-escolas/og-para-escolas.jpg', janela: 'para-escolas.html', faixa: 'Para secretarias e coordenações', t1: 'Escolas', t2: 'e redes',
    sub: 'Material gratuito da BNCC Computação, guia de implantação e formação', pills: ['Gratuito', 'BNCC Computação', 'Formação em IA'],
    url: 'ohtopico.com.br/para-escolas', capturas: ['/material-didatico/bncc/'] },
  { arq: 'computacao-desplugada/og-computacao-desplugada.jpg', janela: 'computacao-desplugada.html', faixa: 'Sem computador · 6º ao 9º ano', t1: 'Computação', t2: 'desplugada',
    sub: 'Atividades para imprimir, com gabarito, versão em braille e moldes táteis', pills: ['Pensamento computacional', 'BNCC Computação', 'Braille'],
    url: 'ohtopico.com.br/computacao-desplugada', capturas: ['/computacao-desplugada/cartoes-de-pontos-binario/'] },
  { arq: 'apoie/og-apoie.jpg', janela: 'apoie.html', faixa: 'Clube no Catarse · de R$ 5 a R$ 300 por mês', t1: 'Apoie', t2: 'o projeto',
    sub: 'O site continua gratuito para todas as escolas; quem apoia entra na área premium', pills: ['5 planos', 'Área premium', 'Cancele quando quiser'],
    url: 'ohtopico.com.br/apoie', capturas: ['/material-didatico/jogos/robo.html'] },
  { arq: 'formacao-para-redes/og-formacao-para-redes.jpg', janela: 'formacao-para-redes.html', faixa: 'Redes municipais · 8 horas por R$ 2.000', t1: 'Formação em IA', t2: 'para a rede',
    sub: 'Diagnóstico, quatro encontros, combinado de uso e retorno em 30 dias', pills: ['Presencial ou on-line', 'Declaração por professor', 'Proposta em PDF'],
    url: 'ohtopico.com.br/formacao-para-redes', capturas: ['/formacao-continuada/'] },
  { arq: 'hora-do-codigo/og-hora-do-codigo.jpg', janela: 'hora-do-codigo.html', faixa: 'De 7 a 13 de dezembro de 2026', t1: 'Hora do', t2: 'Código',
    sub: 'Roteiros de 1 hora do 6º ao 9º ano, com jogos gratuitos e folha para imprimir', pills: ['BNCC Computação', '6º ao 9º ano', 'Gratuito'],
    url: 'ohtopico.com.br/hora-do-codigo', capturas: ['/material-didatico/jogos/robo.html'] },
  { arq: 'calendario-advento/og-calendario-advento.jpg', janela: 'calendario-advento.html', faixa: 'De 1 a 24 de dezembro de 2026', t1: 'Calendário do', t2: 'advento',
    sub: 'Uma janela de computação por dia: desafio, curiosidade ou atividade, com resposta e jogo', pills: ['24 janelas', 'Computação', 'Gratuito'],
    url: 'ohtopico.com.br/calendario-advento', capturas: ['/calendario-advento/'] },
  ...[
    ['index', 'Simuladores', 'no navegador', 'IA, estatística e arquitetura de computadores, sem instalar nada', ['IA', 'Estatística', 'Arquitetura'], '/simuladores/'],
    ['bases', 'Bases', 'numéricas', 'Binário, octal, hexadecimal e complemento de dois, passo a passo', ['Binário', 'Hexadecimal', 'Complemento de dois'], '/simuladores/bases.html'],
    ['cache', 'Memória', 'cache', 'Acertos, faltas e mapeamento da cache, acesso por acesso', ['Mapeamento', 'Acertos e faltas', 'Arquitetura'], '/simuladores/cache.html'],
    ['estatistica', 'Estatística', 'descritiva', 'Média, mediana, desvio padrão e gráficos com os seus dados', ['Média e mediana', 'Desvio padrão', 'Histograma'], '/simuladores/estatistica.html'],
    ['logica', 'Portas', 'lógicas', 'Monte circuitos com AND, OR e NOT e veja a tabela-verdade', ['AND, OR, NOT', 'Circuitos', 'Tabela-verdade'], '/simuladores/logica.html'],
    ['matriz-confusao', 'Matriz de', 'confusão', 'Acurácia, precisão, revocação e F1 de um classificador', ['Precisão', 'Revocação', 'F1'], '/simuladores/matriz-confusao.html'],
    ['mips', 'Mini', 'MIPS', 'Assembly MIPS passo a passo: registradores, memória e formatos R, I e J', ['Assembly', 'Registradores', 'Ciclo da instrução'], '/simuladores/mips.html'],
    ['pipeline-mips', 'Pipeline', 'MIPS', 'As cinco etapas do pipeline, conflitos e adiantamento, ciclo a ciclo', ['Pipeline', 'Conflitos', 'Adiantamento'], '/simuladores/pipeline-mips.html'],
    ['placa-mae', 'Placa-mãe', 'em 3D', 'Gire a placa e descubra o que faz cada componente do computador', ['Processador', 'Memória', 'Barramentos'], '/simuladores/placa-mae.html'],
    ['cpu-por-dentro', 'CPU por', 'dentro', 'O caminho de dados do MIPS em 3D, com a instrução viajando pelo pipeline', ['Caminho de dados', 'Pipeline', '3D'], '/simuladores/cpu-por-dentro.html'],
    ['proxima-palavra', 'A próxima', 'palavra', 'Como um modelo de linguagem escolhe a próxima palavra: probabilidade e temperatura', ['IA generativa', 'Probabilidade', 'Temperatura'], '/simuladores/proxima-palavra.html'],
    ['rede-neural', 'Rede neural', 'treinando', 'Taxa de aprendizado, lote, camadas e sobreajuste, ao vivo', ['Aprendizado de máquina', 'Sobreajuste', 'Ao vivo'], '/simuladores/rede-neural.html'],
    ['regressao', 'Regressão', 'linear', 'Ajuste a reta, veja o erro e faça previsões com os seus pontos', ['Mínimos quadrados', 'Erro', 'Previsão'], '/simuladores/regressao.html'],
    ['significancia', 'Significância', 'entre modelos', 'Quando a diferença entre dois modelos é real e quando é sorte', ['Teste estatístico', 'Valor-p', 'Modelos'], '/simuladores/significancia.html']
  ].map(([nome, t1, t2, sub, pills, pag]) => ({ arq: `simuladores/img/og-${nome}.jpg`, janela: pag.split('/').pop() || 'simuladores.html',
    faixa: 'Simulador gratuito', t1, t2, sub, pills, url: 'ohtopico.com.br' + pag.replace(/index\.html$|\.html$/, ''), capturas: [pag] })),
  /* Laboratório 3D: uma imagem por página, em material-didatico/3d/img/og-<página>.jpg. Cada página nova entra
     aqui e aponta o og:image para esse arquivo; o gerar.js do material usa a mesma imagem nos dados estruturados. */
  ...[
    ['torre-recursao', 'Torre da', 'recursão', 'Torre de Hanói em 3D: resolva, ensine a regra ao robô e veja a pilha de chamadas', ['Recursão', 'EF08CO01', '8º ano']],
    ['carro-que-aprende', 'Carro que', 'aprende', 'Um carrinho 3D aprende a pista por tentativa e erro: ajuste as recompensas e veja a IA trapacear', ['IA', 'Aprendizado por reforço', '8º e 9º ano']],
    ['cozinha-paralela', 'Cozinha', 'paralela', 'Robôs cozinheiros dividem os pedidos, disputam a panela e caem num impasse', ['Paralelismo', 'EF08CO05', '8º ano']],
    ['cidade-infectada', 'Cidade', 'infectada', 'Um malware se espalha pelo bairro: defenda a rede com firewall, atualização e backup', ['Segurança', 'EF09CO04', '8º e 9º ano']],
    ['tanque', 'Enche o', 'tanque', 'Prismas, cilindros e cones enchendo de água: estime o volume antes de ver', ['Volume', 'EF09MA19', '8º e 9º ano']],
    ['cofre-das-chaves', 'Cofre das', 'chaves', 'Disco de César, cadeados e mistura de tintas: como combinar uma chave secreta sem enviá-la', ['Criptografia', 'EF09CO05', '8º e 9º ano']],
    ['maquina-estados', 'Máquina de', 'estados', 'Catraca, semáforo e elevador que obedecem ao diagrama que você desenha', ['Autômatos', 'EF09CO03', '9º ano']],
    ['escada-pitagoras', 'Escada de', 'Pitágoras', 'Encoste escadas em prédios 3D, ache a diagonal da caixa e termine na diagonal do cubo', ['Teorema de Pitágoras', 'EF09MA13', '9º ano']],
    ['dados-verdade', 'Dados de', 'verdade', 'Lance 10, 100 e 1000 vezes e veja a frequência chegar perto da probabilidade', ['Probabilidade', 'Dado viciado', '6º ao 9º ano']],
    ['arvore-viva', 'Árvore', 'viva', 'Árvore de busca e pastas em 3D: insira, busque e veja a árvore crescer', ['Árvores', 'EF09CO01', '6º e 9º ano']],
    ['olhos-ia', 'Olhos', 'da IA', 'Uma rua 3D vista pela câmera de um assistente para pessoas cegas, com os acertos e os erros da IA', ['IA e acessibilidade', 'EF09CO07', '8º e 9º ano']],
    ['espaco-palavras', 'Espaço das', 'palavras', 'Palavras parecidas ficam perto: analogias e o viés que a IA aprende dos textos', ['Embeddings', 'Viés', 'EF09CO07']]
  ].map(([nome, t1, t2, sub, pills]) => ({ arq: `material-didatico/3d/img/og-${nome}.jpg`, janela: `${nome}.html`,
    faixa: 'Laboratório 3D · gratuito', t1, t2, sub, pills, url: `ohtopico.com.br/material-didatico/3d/${nome}`, capturas: [`/material-didatico/3d/${nome}.html`] })),
  /* Jogos com imagem própria, em material-didatico/jogos/img/og-<página>.jpg; os outros jogos usam a capa do material.
     O #captura pede à página para abrir sem a tela de boas-vindas. */
  ...[
    ['fabrica-logica', 'Fábrica', 'Lógica', 'Uma fábrica de componentes com um andar por setor: algoritmos, dados, planilhas, redes e decisões', ['Computação', 'Simulação', '6º ao 9º ano']],
    ['jogo-dos-icones', 'Jogo dos', 'Ícones', 'Você reconhece um programa só pelo ícone? Aplicativos de hoje e clássicos da internet, com uma curiosidade em cada resposta', ['Computação', 'Quiz', '5º ao 9º ano']],
    ['achados-da-convencao', 'Achados da', 'Convenção', 'Uma convenção de computação lotada e objetos perdidos na multidão: ache todos e descubra para que serve cada um', ['Computação', 'Objetos escondidos', '2º ao 5º ano']],
    ['valor-moeda', 'Adivinhe o valor', 'da moeda', 'Numismática na aula: moedas do Real, porta-moedas, cruzeiro em real e moedas de coleção', ['Matemática', 'Numismática', '6º e 7º ano']],
    ['cunhe-moeda', 'Cunhe sua', 'própria moeda', 'Metal, diâmetro, área, simetria e custo: desenhe e cunhe a moeda da turma', ['Matemática', 'Numismática', '7º e 8º ano']]
  ].map(([nome, t1, t2, sub, pills]) => ({ arq: `material-didatico/jogos/img/og-${nome}.jpg`, janela: `${nome}.html`,
    faixa: 'Jogo · gratuito', t1, t2, sub, pills, url: `ohtopico.com.br/material-didatico/jogos/${nome}`, capturas: [`/material-didatico/jogos/${nome}.html#captura`] })),
  { arq: 'mundo/og-mundo.jpg', janela: 'mundo.html', faixa: 'Jogo para explorar o site', t1: 'Mundo', t2: 'do site',
    sub: 'Missões, perguntas da BNCC e itens: cada casa abre um jogo, um recurso 3D ou um simulador', pills: ['Missões', 'Jogos e 3D', 'Simuladores'],
    url: 'ohtopico.com.br/mundo', capturas: ['/mundo/'] },
  { arq: 'freebies/simulador/og-simulador.jpg', janela: 'simulador-financeiro.html', faixa: 'Educação financeira', t1: 'Simulador', t2: 'financeiro',
    sub: 'Juros, parcelas e poupança para simular com a turma', pills: ['Juros', 'Parcelas', 'Poupança'],
    url: 'ohtopico.com.br/freebies/simulador', capturas: ['/freebies/simulador/'] },
  { arq: 'teste-proficiencia-informatica/og-teste-proficiencia-informatica.jpg', janela: 'teste.exe', faixa: 'Teste gratuito · 10 minutos', t1: 'Teste de', t2: 'informática',
    sub: '24 perguntas: computador, arquivos, internet, segurança, planilhas e lógica', pills: ['4 níveis', '6 áreas', 'BNCC Computação'],
    url: 'ohtopico.com.br/teste-proficiencia-informatica', capturas: ['/teste-proficiencia-informatica/'] },
  { arq: 'computacao-na-escola/og-computacao-na-escola.jpg', janela: 'guia-computacao.html', faixa: 'Guia para a coordenação', t1: 'Computação', t2: 'na escola',
    sub: 'O que a BNCC pede, formatos possíveis e um roteiro em seis passos', pills: ['BNCC Computação', 'Sem laboratório', '6º ao 9º ano'],
    url: 'ohtopico.com.br/computacao-na-escola', capturas: ['/material-didatico/bncc/'] },
  { arq: 'formacao-tecnologias-educacionais/og-formacao-tecnologias-educacionais.jpg', janela: 'tecnologias.exe', faixa: 'Individual ou para a equipe', t1: 'Formação em', t2: 'tecnologias',
    sub: 'Treinamento prático para professores e equipes, com as tarefas reais da escola', pills: ['Turma virtual', 'IA e BNCC', 'Acessibilidade'],
    url: 'ohtopico.com.br/formacao-tecnologias-educacionais', capturas: ['/tech-pra-prof/'] },
  /* Página de links (bio do Instagram): imagem de compartilhamento e prévias dos cartões sem imagem própria. */
  { arq: 'links/og-links.jpg', janela: 'links.html', faixa: 'Júlia Roberta Quoos Alves', t1: 'Computação', t2: 'para escolas',
    sub: 'Mundo, material didático, mentoria, formação de professores e blog', pills: ['Gratuito', 'BNCC Computação', 'IA para professores'],
    url: 'ohtopico.com.br/links', capturas: ['/mundo/', '/material-didatico/', '/mentoria/'] },
  { arq: 'links/img/curriculo.jpg', janela: 'curriculo.html', faixa: 'Docência, dados e IA', t1: 'Currículo', t2: 'e projetos',
    sub: 'Formação, experiência em sala de aula e projetos de ciência de dados', pills: ['Mestranda na UFSM', 'Professora', 'Dados e IA'],
    url: 'ohtopico.com.br/curriculo', capturas: ['/curriculo/'] },
  { arq: 'links/img/mentoria.jpg', janela: 'mentoria.exe', faixa: 'Encontros on-line individuais', t1: 'Mentoria para', t2: 'professores',
    sub: 'IA na prática, com ética e segurança, a partir da sua realidade', pills: ['IA para professores', 'LGPD', 'Planejamento'],
    url: 'ohtopico.com.br/mentoria', capturas: ['/mentoria/'] },
  { arq: 'links/img/blog.jpg', janela: 'blog.html', faixa: 'Textos para professores', t1: 'Blog', t2: 'Júlia Quoos',
    sub: 'BNCC Computação, IA na escola e ideias para a sala de aula', pills: ['BNCC Computação', 'IA na escola', 'Prompts prontos'],
    url: 'ohtopico.com.br/blog', capturas: ['/blog/'] },
  { arq: 'lei-do-celular-nas-escolas/og-lei-do-celular-nas-escolas.jpg', janela: 'lei-celular.html', faixa: 'Guia para professores', t1: 'Lei do celular', t2: 'nas escolas',
    sub: 'O que a Lei 15.100 permite e atividades de cultura digital da BNCC', pills: ['Lei 15.100/2025', 'Uso pedagógico', '6º ano ao Médio'],
    url: 'ohtopico.com.br/lei-do-celular-nas-escolas', capturas: ['/material-didatico/bncc/'] },
  { arq: 'matematica-adaptada/og-matematica-adaptada.jpg', janela: 'matematica-adaptada.html', faixa: 'Fichas para imprimir', t1: 'Matemática', t2: 'adaptada',
    sub: 'Para alunos com diferentes necessidades, em três níveis de apoio', pills: ['Versões A, B e C', 'BNCC', 'Gratuito'],
    url: 'ohtopico.com.br/matematica-adaptada', capturas: ['/matematica-adaptada/fichas/contar-e-mostrar-quantidades/#folhas'] },
  { arq: 'pensamento-computacional/og-pensamento-computacional.jpg', janela: 'pensamento-computacional.html', faixa: 'BNCC Computação · com e sem computador', t1: 'Pensamento', t2: 'computacional',
    sub: 'Os quatro pilares, atividades para imprimir e as habilidades da BNCC', pills: ['Decomposição', 'Abstração', 'Algoritmos'],
    url: 'ohtopico.com.br/pensamento-computacional', capturas: ['/pensamento-computacional/'] },
  { arq: 'material-didatico/assets/og-curriculos-estaduais.jpg', janela: 'curriculos-estaduais.html', faixa: 'BNCC Computação · 27 estados', t1: 'Currículos de', t2: 'Computação',
    sub: 'Quais redes estaduais já publicaram o próprio documento, com a fonte oficial', pills: ['Mapa do Brasil', 'Fontes oficiais', 'Atualizado em 2026'],
    url: 'ohtopico.com.br/material-didatico/bncc', capturas: ['/material-didatico/bncc/curriculos-estaduais/'] }
];

/* Pins do Pinterest (1000 × 1500, proporção 2:3). Mesmo visual, com a captura grande embaixo do título;
   o rodapé leva o nome completo, como nas postagens.
   Professores procuram "atividade para imprimir" e "BNCC" no Pinterest, então cada pin aponta para uma
   página específica (ficha, habilidade, jogo). Sem foto pessoal: só capturas do conteúdo. */
const PINS = [
  { arq: 'bncc-computacao', janela: 'bncc', faixa: 'Gratuito · 6º ao 9º ano', t1: 'BNCC', t2: 'Computação',
    sub: 'As 42 habilidades com plano de aula, slides, jogos, fichas e listas', pills: ['Plano de aula', 'Slides', 'Fichas'],
    url: 'ohtopico.com.br/material-didatico/bncc', captura: '/material-didatico/bncc/' },
  { arq: 'fichas-para-imprimir', janela: 'fichas.html', faixa: 'Para imprimir · gratuito', t1: 'Fichas', t2: 'para imprimir',
    sub: 'Atividades de Computação e Matemática no papel, com gabarito', pills: ['Desplugada', 'Gabarito', 'BNCC'],
    url: 'ohtopico.com.br/material-didatico', captura: '/material-didatico/fichas/mapa-bairros/' },
  { arq: 'planos-de-aula', janela: 'planos.html', faixa: 'BNCC · 6º ao 9º ano', t1: 'Planos', t2: 'de aula',
    sub: 'Objetivos, etapas, avaliação e acessibilidade, prontos para usar', pills: ['Computação', 'Matemática', 'Grátis'],
    url: 'ohtopico.com.br/material-didatico', captura: '/material-didatico/planos/algoritmos-papel-ao-robo/' },
  { arq: 'jogos-com-plano-de-aula', janela: 'jogos', faixa: 'No navegador · sem cadastro', t1: '44 jogos', t2: 'educativos',
    sub: 'Cada jogo vem com plano de aula e habilidade da BNCC', pills: ['Computação', 'Matemática', 'Celular e PC'],
    url: 'ohtopico.com.br/material-didatico/jogos', captura: '/material-didatico/jogos/' },
  { arq: 'laboratorio-3d', janela: 'laboratorio-3d', faixa: 'Gire, aproxime, experimente', t1: 'Laboratório', t2: '3D',
    sub: 'Matemática e Computação em cenas 3D que funcionam no navegador', pills: ['Volume', 'Pitágoras', 'IA'],
    url: 'ohtopico.com.br/material-didatico', captura: '/material-didatico/3d/cubo-rgb.html' },
  { arq: 'ia-para-professores', janela: 'ia-pra-prof', faixa: 'Guia gratuito', t1: 'IA para', t2: 'professores',
    sub: 'Como usar inteligência artificial no planejamento, com ética e segurança', pills: ['Prompts', 'Ética', 'LGPD'],
    url: 'ohtopico.com.br/ia-pra-prof', captura: '/ia-pra-prof/' },
  { arq: 'formacao-professores-ia', janela: 'formacao-continuada', faixa: 'Escolas e redes de ensino', t1: 'Formação em', t2: 'IA',
    sub: 'Formação continuada de professores em IA, com diagnóstico e acompanhamento', pills: ['Diagnóstico', 'Oficinas', 'Regras de uso'],
    url: 'ohtopico.com.br/formacao-continuada', captura: '/formacao-continuada/' },
  { arq: 'mentoria-professores', janela: 'mentoria', faixa: 'Individual e on-line', t1: 'Mentoria para', t2: 'professores',
    sub: 'IA na prática, a partir das tarefas reais da sua semana', pills: ['Professores', 'Coordenação', 'Gestão'],
    url: 'ohtopico.com.br/mentoria', captura: '/mentoria/' },
  { arq: 'mundo', janela: 'mundo.html', faixa: 'Jogo gratuito · no navegador', t1: 'Mundo', t2: 'do site',
    sub: 'Uma vila para explorar: missões com perguntas da BNCC, casa, pet e jogos em cada porta', pills: ['Missões', 'BNCC', 'Pet e casa'],
    url: 'ohtopico.com.br/mundo', captura: '/mundo/' },
  // jogos: cada pin leva para a página do jogo, que já traz o plano de aula
  ...[
    ['robo', 'Robô', 'Coletor', 'Monte a sequência de comandos com repetição e leve o robô até as estrelas', ['Algoritmos', 'EF06CO02', '6º e 7º ano']],
    ['golpe', 'Golpe ou', 'seguro?', 'Mensagens, links e pedidos de dados: decida o que é golpe e aprenda os sinais', ['Segurança digital', 'EF07CO07', '7º ao 9º ano']],
    ['fabrica-logica', 'Fábrica', 'Lógica', 'Uma fábrica com um andar por setor: algoritmos, dados, planilhas e decisões', ['Computação', 'Simulação', '6º ao 9º ano']],
    ['python', 'Horta em', 'Python', 'Aprenda Python cuidando da horta da escola, em 21 missões', ['Programação', 'Python', '7º ao 9º ano']],
    ['tangram', 'Tangram', 'online', 'Monte figuras com as 7 peças e descubra a fração e a área de cada uma', ['Geometria', 'Frações', '6º e 7º ano']]
  ].map(([nome, t1, t2, sub, pills]) => ({ arq: `jogo-${nome}`, janela: `${nome}.html`, faixa: 'Jogo gratuito · no navegador',
    t1, t2, sub, pills, url: `ohtopico.com.br/material-didatico/jogos/${nome}`, captura: `/material-didatico/jogos/${nome}.html#captura`, rolar: true })),
  ...[
    ['programando-colega-robo', 'Colega', 'robô', 'Um aluno programa, o outro executa: algoritmos sem computador', ['Algoritmos', 'EF06CO02', '6º e 7º ano']],
    ['disco-cifra-cesar', 'Cifra de', 'César', 'Disco para recortar e montar, com mensagens para cifrar e decifrar', ['Criptografia', 'EF09CO05', '8º e 9º ano']],
    ['batalha-naval-cartesiana', 'Batalha naval', 'cartesiana', 'Duas malhas de −5 a 5 para jogar em dupla e treinar coordenadas', ['Plano cartesiano', 'EF07MA03', '6º e 7º ano']],
    ['detetive-golpes-senhas-fortes', 'Detetive', 'de golpes', 'Encontre os sinais de golpe nas mensagens e avalie senhas', ['Segurança', 'EF07CO07', '7º ano']],
    ['mensagem-pacotes', 'Mensagem em', 'pacotes', 'Cartões recortáveis para simular a internet na sala de aula', ['Internet', 'EF06CO07', '6º ao 8º ano']],
    ['caca-aos-bugs-papel', 'Caça aos', 'bugs', 'Quatro programas com erros para achar e corrigir com teste de mesa', ['Depuração', 'EF07CO02', '7º ano']],
    ['barras-fracoes', 'Barras de', 'frações', 'Pinte, compare e encontre frações equivalentes, com a parede de frações', ['Frações', 'EF06MA07', '6º ano']],
    ['ordenar-buscar-cartoes', 'Ordenar e', 'buscar', 'Cartões para recortar: ordenação por seleção e busca binária', ['Algoritmos', 'EF08CO03', '8º ano']],
    ['arvore-decisao-adivinhe-animal', 'Árvore de', 'decisão', 'Perguntas de sim ou não que separam oito animais', ['Árvores', 'EF09CO01', '9º ano']],
    ['mapa-internet-rede-redes', 'Mapa da', 'internet', 'Provedores, ponto de troca e servidor: trace o caminho dos dados', ['Redes', 'EF08CO06', '8º ano']]
  ].map(([nome, t1, t2, sub, pills]) => ({ arq: `ficha-${nome}`, janela: 'ficha para imprimir', faixa: 'Ficha para imprimir · grátis',
    t1, t2, sub, pills, url: `ohtopico.com.br/material-didatico/fichas/${nome}`, captura: `/material-didatico/fichas/${nome}/` }))
];

const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function modelo(o, fotos) {
  const pillCls = ['p-verde', 'p-amarelo', ''];
  const capturas = fotos.length === 1
    ? `<div class="shot um"><img src="${fotos[0]}" alt=""></div>`
    : `<div class="grade">${fotos.map(f => `<div class="shot"><img src="${f}" alt=""></div>`).join('')}</div>`;
  return `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;600&family=Lexend:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; margin: 0; }
  body { width: 1200px; height: 630px; background: #f4f4f2 radial-gradient(#d9d9d6 1.2px, transparent 1.2px) 0 0 / 22px 22px; font-family: Lexend, sans-serif; color: #111; position: relative; overflow: hidden; }
  .win { position: absolute; left: 50px; top: 34px; width: 1090px; height: 520px; background: #fff; border: 3px solid #111; border-radius: 26px; box-shadow: 16px 16px 0 #111; overflow: hidden; }
  .bar { height: 52px; border-bottom: 3px solid #111; display: flex; align-items: center; padding: 0 26px; background: #f4f4f2; }
  .bar b { font-family: Fredoka; font-weight: 800; font-size: 18px; letter-spacing: .12em; text-transform: uppercase; }
  .dots { margin-left: auto; display: flex; gap: 9px; } .dots i { width: 22px; height: 22px; border: 2.5px solid #111; border-radius: 50%; }
  .body { display: flex; height: 462px; }
  .txt { flex: 0 0 580px; padding: 40px 20px 0 56px; height: 462px; overflow: hidden; }
  .faixa { display: inline-flex; align-items: center; gap: 10px; border: 2.5px solid #111; border-radius: 99px; padding: 6px 16px; font-family: Fredoka; font-weight: 800; font-size: 15px; letter-spacing: .1em; text-transform: uppercase; }
  .faixa i { width: 6px; height: 18px; background: #1f8a4c; border-radius: 2px; }
  h1 { font-family: Fredoka; font-weight: 800; font-size: 84px; line-height: .98; text-transform: uppercase; margin: 22px 0 14px; letter-spacing: .01em; }
  h1 span { display: inline-block; background: #fff06a; padding: 4px 12px 0; margin-left: -12px; }
  p.sub { font-size: 23px; color: #4a4a4a; line-height: 1.32; max-width: 500px; }
  .pills { display: flex; gap: 10px; margin-top: 22px; flex-wrap: wrap; }
  .pills span { border: 2px solid #111; border-radius: 99px; padding: 7px 16px; font-size: 17px; font-weight: 500; }
  .p-verde { background: #dff3e6; } .p-amarelo { background: #fff06a; }
  .vis { flex: 1; padding: 30px 30px 30px 10px; }
  .shot { border: 2.5px solid #111; border-radius: 16px; overflow: hidden; background: #fff; }
  .shot img { width: 100%; height: 100%; object-fit: cover; object-position: top left; display: block; }
  .um { height: 100%; transform: rotate(1.5deg); box-shadow: 8px 8px 0 #111; }
  .grade { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; height: 100%; }
  .grade .shot { box-shadow: 5px 5px 0 #111; }
  .rod { position: absolute; left: 54px; right: 58px; bottom: 18px; display: flex; align-items: center; justify-content: space-between; }
  .rod b { font-family: Fredoka; font-weight: 800; font-size: 22px; letter-spacing: .2em; text-transform: uppercase; }
  .rod span { border: 2px solid #111; border-radius: 99px; padding: 5px 18px; font-size: 19px; background: #fff; }
</style></head><body>
<div class="win">
  <div class="bar"><b>${esc(o.janela)}</b><div class="dots"><i></i><i></i><i></i></div></div>
  <div class="body">
    <div class="txt">
      <div class="faixa"><i></i>${esc(o.faixa)}</div>
      <h1>${esc(o.t1)}<br><span>${esc(o.t2)}</span></h1>
      <p class="sub">${esc(o.sub)}</p>
      <div class="pills">${o.pills.map((p, i) => `<span class="${pillCls[i] || ''}">${esc(p)}</span>`).join('')}</div>
    </div>
    <div class="vis">${capturas}</div>
  </div>
</div>
<div class="rod"><b>Júlia Quoos</b><span>${esc(o.url)}</span></div>
</body></html>`;
}

function modeloPin(o, foto) {
  const pillCls = ['p-verde', 'p-amarelo', ''];
  return `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;600&family=Lexend:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; margin: 0; }
  body { width: 1000px; height: 1500px; background: #f4f4f2 radial-gradient(#d9d9d6 1.4px, transparent 1.4px) 0 0 / 26px 26px; font-family: Lexend, sans-serif; color: #111; position: relative; overflow: hidden; }
  .win { position: absolute; left: 44px; top: 40px; width: 900px; height: 1340px; background: #fff; border: 3px solid #111; border-radius: 30px; box-shadow: 16px 16px 0 #111; overflow: hidden; display: flex; flex-direction: column; }
  .bar { flex: 0 0 60px; border-bottom: 3px solid #111; display: flex; align-items: center; padding: 0 30px; background: #f4f4f2; }
  .bar b { font-family: Fredoka; font-weight: 800; font-size: 20px; letter-spacing: .12em; text-transform: uppercase; }
  .dots { margin-left: auto; display: flex; gap: 10px; } .dots i { width: 24px; height: 24px; border: 2.5px solid #111; border-radius: 50%; }
  .txt { padding: 44px 56px 0; }
  .faixa { display: inline-flex; align-items: center; gap: 10px; border: 2.5px solid #111; border-radius: 99px; padding: 7px 18px; font-family: Fredoka; font-weight: 800; font-size: 19px; letter-spacing: .1em; text-transform: uppercase; }
  .faixa i { width: 7px; height: 20px; background: #1f8a4c; border-radius: 2px; }
  h1 { font-family: Fredoka; font-weight: 800; font-size: 104px; line-height: .98; text-transform: uppercase; margin: 26px 0 18px; letter-spacing: .01em; }
  h1 span { display: inline-block; background: #fff06a; padding: 4px 14px 0; margin-left: -14px; }
  p.sub { font-size: 30px; color: #4a4a4a; line-height: 1.3; }
  .pills { display: flex; gap: 12px; margin-top: 24px; flex-wrap: wrap; }
  .pills span { border: 2px solid #111; border-radius: 99px; padding: 8px 20px; font-size: 22px; font-weight: 500; }
  .p-verde { background: #dff3e6; } .p-amarelo { background: #fff06a; }
  .vis { flex: 1; min-height: 0; padding: 36px 52px 48px; }
  .shot { height: 100%; border: 3px solid #111; border-radius: 18px; overflow: hidden; background: #fff; transform: rotate(1.2deg); box-shadow: 9px 9px 0 #111; }
  .shot img { width: 100%; height: 100%; object-fit: cover; object-position: top center; display: block; }
  .rod { position: absolute; left: 48px; right: 52px; bottom: 34px; display: flex; align-items: center; justify-content: space-between; gap: 16px; }
  .rod b { font-family: Fredoka; font-weight: 800; font-size: 22px; letter-spacing: .06em; text-transform: uppercase; white-space: nowrap; }
  .rod span { border: 2px solid #111; border-radius: 99px; padding: 6px 18px; font-size: 20px; background: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style></head><body>
<div class="win">
  <div class="bar"><b>${esc(o.janela)}</b><div class="dots"><i></i><i></i><i></i></div></div>
  <div class="txt">
    <div class="faixa"><i></i>${esc(o.faixa)}</div>
    <h1>${esc(o.t1)}<br><span>${esc(o.t2)}</span></h1>
    <p class="sub">${esc(o.sub)}</p>
    <div class="pills">${o.pills.map((p, i) => `<span class="${pillCls[i] || ''}">${esc(p)}</span>`).join('')}</div>
  </div>
  <div class="vis"><div class="shot"><img src="${foto}" alt=""></div></div>
</div>
<div class="rod"><b>Júlia Roberta Quoos Alves</b><span>${esc(o.url)}</span></div>
</body></html>`;
}

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.geojson': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.wasm': 'application/wasm' };
function servidor() {
  return new Promise(res => {
    const srv = http.createServer((req, resp) => {
      let f = path.join(RAIZ, decodeURIComponent(new URL(req.url, 'http://x').pathname));
      if (!f.startsWith(RAIZ)) { resp.writeHead(403); return resp.end(); }
      if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
      if (!fs.existsSync(f)) { resp.writeHead(404); return resp.end(); }
      resp.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(resp);
    });
    srv.listen(0, '127.0.0.1', () => res(srv));
  });
}
async function navegador() {
  try { return await require('playwright').chromium.launch(); } catch (e) { /* sem o pacote completo */ }
  return require('playwright-core').chromium.launch({ channel: 'chrome' });
}

// captura a página como o professor vê no notebook: tema claro, sem a barra do topo
async function capturar(browser, url, viewport, rolar) {
  const p = await browser.newPage({ viewport, colorScheme: 'light' });
  await p.goto(url, { waitUntil: 'load' });
  await p.addStyleTag({ content: '#topbar, .topbar, header.site, .estrelas, [class*="estrela"] { display: none !important; }' });
  // cenas 3D só carregam depois do clique em "Iniciar a cena 3D"
  const iniciar = await p.$('.lab-iniciar');
  if (iniciar) { await iniciar.click(); await p.waitForSelector('#palco canvas', { timeout: 15000 }).catch(() => {}); }
  // rolar: pula o cabeçalho da página do jogo (título, habilidades, "Como jogar") e mostra o jogo
  if (rolar) await p.evaluate(() => { const d = document.querySelector('details'); if (d) window.scrollTo(0, d.getBoundingClientRect().bottom + scrollY - 8); });
  await p.waitForTimeout(1500);
  const png = 'data:image/png;base64,' + (await p.screenshot()).toString('base64');
  await p.close();
  return png;
}

// diminui o título até tudo caber e nenhuma palavra passar da largura
async function renderizar(browser, html, viewport, saida, alturaTexto) {
  const p = await browser.newPage({ viewport });
  await p.setContent(html, { waitUntil: 'networkidle' });
  await p.evaluate(async ([inicio, maxAltura]) => {
    await document.fonts.ready;
    const h1 = document.querySelector('h1'), txt = document.querySelector('.txt');
    let t = inicio;
    const passa = () => (maxAltura ? txt.offsetHeight > maxAltura : txt.scrollHeight > txt.clientHeight) || h1.scrollWidth > h1.clientWidth + 2
      || [...h1.querySelectorAll('span')].some(s => s.getBoundingClientRect().right > txt.getBoundingClientRect().right);
    while (t > 40 && passa()) { t -= 2; h1.style.fontSize = t + 'px'; }
  }, [parseInt(html.match(/h1 \{[^}]*font-size: (\d+)px/)[1], 10), alturaTexto || 0]);
  fs.mkdirSync(path.dirname(saida), { recursive: true });
  await p.screenshot({ path: saida, type: 'jpeg', quality: 86 });
  await p.close();
}

async function main() {
  const args = process.argv.slice(2);
  const pinterest = args[0] === '--pinterest';
  const srv = await servidor();
  const base = `http://127.0.0.1:${srv.address().port}`;
  const browser = await navegador();
  const cache = {};
  const foto = async (pag, viewport, rolar) => cache[pag + viewport.height + !!rolar] || (cache[pag + viewport.height + !!rolar] = await capturar(browser, base + pag, viewport, rolar));
  try {
    if (pinterest) {
      const pasta = path.resolve(args[1] || path.join(__dirname, 'pinterest'));
      for (const o of PINS) {
        // captura em pé, no formato do espaço que sobra embaixo do título
        const saida = path.join(pasta, `pin-${o.arq}.jpg`);
        await renderizar(browser, modeloPin(o, await foto(o.captura, { width: 1000, height: 1150 }, o.rolar)), { width: 1000, height: 1500 }, saida, 560);
        console.log('gerado', path.relative(process.cwd(), saida));
      }
      return;
    }
    for (const o of IMAGENS.filter(o => !args[0] || o.arq.includes(args[0]))) {
      const fotos = [];
      for (const pag of o.capturas) fotos.push(await foto(pag, { width: 1000, height: 820 }));
      await renderizar(browser, modelo(o, fotos), { width: 1200, height: 630 }, path.join(RAIZ, o.arq));
      console.log('gerada', o.arq);
    }
  } finally {
    await browser.close();
    srv.close();
  }
}
module.exports = { IMAGENS, PINS };
if (require.main === module) main().catch(e => { console.error(e); process.exit(1); });
