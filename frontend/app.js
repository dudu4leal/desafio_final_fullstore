const DIAS = ["dom", "seg", "ter", "qua", "qui", "sex", "sab"];

const estado = {
  loja: null,
  inicio: null,
  fim: null,
  cobertura: {},
  colaboradores: [],
  trabalham: new Map(),
  pontos: [],
  alterado: false,
};

class ErroApi extends Error {
  constructor(codigo, detalhe) {
    super(`${codigo}: ${detalhe}`);
    this.codigo = codigo;
  }
}

async function pedir(metodo, caminho, corpo) {
  const opcoes = { method: metodo, headers: {} };
  if (corpo !== undefined) {
    opcoes.headers["Content-Type"] = "application/json";
    opcoes.body = JSON.stringify(corpo);
  }
  const resposta = await fetch(caminho, opcoes);
  const texto = await resposta.text();
  let conteudo = null;
  if (texto) {
    try {
      conteudo = JSON.parse(texto);
    } catch {
      throw new ErroApi("RESPOSTA_INVALIDA", `resposta não é JSON (HTTP ${resposta.status})`);
    }
  }
  if (!resposta.ok) {
    const erro = (conteudo && conteudo.error) || {};
    throw new ErroApi(erro.code || "ERRO", erro.detail || `HTTP ${resposta.status}`);
  }
  return conteudo ? conteudo.data : null;
}

function datasDoPeriodo() {
  const datas = [];
  const fim = new Date(`${estado.fim}T00:00:00Z`);
  for (
    let dia = new Date(`${estado.inicio}T00:00:00Z`);
    dia <= fim;
    dia.setUTCDate(dia.getUTCDate() + 1)
  ) {
    datas.push(new Date(dia));
  }
  return datas;
}

function iso(dia) {
  return dia.toISOString().slice(0, 10);
}

function formatarData(texto) {
  const [, mes, dia] = texto.split("-");
  return `${dia}/${mes}`;
}

function siglaDe(dataIso) {
  return DIAS[new Date(`${dataIso}T00:00:00Z`).getUTCDay()];
}

function avisar(mensagem, erro = true) {
  const caixa = document.getElementById("aviso");
  caixa.textContent = mensagem;
  caixa.classList.toggle("oculto", !mensagem);
  caixa.classList.toggle("erro", Boolean(mensagem) && erro);
}

function escalaAtual() {
  return {
    loja: estado.loja.id,
    inicio: estado.inicio,
    fim: estado.fim,
    trabalham: Object.fromEntries(
      [...estado.trabalham.entries()]
        .map(([dia, ids]) => [dia, [...ids].sort()])
        .sort(([a], [b]) => a.localeCompare(b))
    ),
  };
}

function desenharColaboradores() {
  const corpo = document.querySelector("#tabela-colaboradores tbody");
  corpo.textContent = "";
  for (const colaborador of estado.colaboradores) {
    const linha = document.createElement("tr");
    const celulas = [
      colaborador.id,
      colaborador.nome,
      colaborador.cargo,
      formatarData(colaborador.data_admissao),
      colaborador.data_desligamento ? formatarData(colaborador.data_desligamento) : "—",
      `${colaborador.dias_trabalho_semana}x2`,
    ];
    for (const valor of celulas) {
      const celula = document.createElement("td");
      celula.textContent = valor;
      linha.appendChild(celula);
    }
    corpo.appendChild(linha);
  }
}

function desenharGrade() {
  const tabela = document.getElementById("tabela-escala");
  tabela.textContent = "";
  const datas = datasDoPeriodo();

  const cabecalho = document.createElement("thead");
  const linhaCabecalho = document.createElement("tr");
  const canto = document.createElement("th");
  canto.className = "colaborador";
  canto.textContent = "Colaborador";
  linhaCabecalho.appendChild(canto);
  for (const dia of datas) {
    const chave = iso(dia);
    const th = document.createElement("th");
    th.dataset.dia = chave;
    th.className = "dia";
    if (dia.getUTCDay() === 0 || dia.getUTCDay() === 6) th.classList.add("fim-de-semana");
    const numero = document.createElement("span");
    numero.className = "numero";
    numero.textContent = String(dia.getUTCDate());
    const sigla = document.createElement("span");
    sigla.className = "sigla";
    sigla.textContent = DIAS[dia.getUTCDay()];
    th.append(numero, sigla);
    linhaCabecalho.appendChild(th);
  }
  cabecalho.appendChild(linhaCabecalho);
  tabela.appendChild(cabecalho);

  const corpo = document.createElement("tbody");
  for (const colaborador of estado.colaboradores) {
    const linha = document.createElement("tr");
    linha.dataset.colaborador = colaborador.id;
    const nome = document.createElement("th");
    nome.className = "colaborador";
    nome.textContent = colaborador.nome;
    linha.appendChild(nome);
    for (const dia of datas) {
      const chave = iso(dia);
      const celula = document.createElement("td");
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "celula";
      botao.dataset.dia = chave;
      botao.dataset.colaborador = colaborador.id;
      botao.addEventListener("click", () => alternar(chave, colaborador.id));
      celula.appendChild(botao);
      linha.appendChild(celula);
    }
    corpo.appendChild(linha);
  }
  tabela.appendChild(corpo);

  const rodape = document.createElement("tfoot");
  const linhaRodape = document.createElement("tr");
  const rotulo = document.createElement("th");
  rotulo.className = "colaborador";
  rotulo.textContent = "Escalados / mínimo";
  linhaRodape.appendChild(rotulo);
  for (const dia of datas) {
    const th = document.createElement("th");
    th.dataset.dia = iso(dia);
    linhaRodape.appendChild(th);
  }
  rodape.appendChild(linhaRodape);
  tabela.appendChild(rodape);

  pintar();
}

function alternar(dia, colaborador) {
  const conjunto = estado.trabalham.get(dia) || new Set();
  if (conjunto.has(colaborador)) conjunto.delete(colaborador);
  else conjunto.add(colaborador);
  if (conjunto.size === 0) estado.trabalham.delete(dia);
  else estado.trabalham.set(dia, conjunto);
  estado.pontos = [];
  estado.alterado = true;
  pintar();
}

function pintar() {
  for (const botao of document.querySelectorAll("button.celula")) {
    const trabalha = (estado.trabalham.get(botao.dataset.dia) || new Set()).has(
      botao.dataset.colaborador
    );
    botao.classList.toggle("trabalha", trabalha);
    botao.setAttribute("aria-pressed", String(trabalha));
    botao.title = `${botao.dataset.colaborador} em ${formatarData(botao.dataset.dia)}: ${
      trabalha ? "trabalha" : "folga"
    }`;
  }
  pintarCobertura();
  mostrarPontos();
}

function pintarCobertura() {
  for (const th of document.querySelectorAll("#tabela-escala th.dia")) {
    const dia = th.dataset.dia;
    const total = (estado.trabalham.get(dia) || new Set()).size;
    const minimo = estado.cobertura[siglaDe(dia)] ?? 0;
    th.title = `${total} de ${minimo} pessoas (mínimo de ${siglaDe(dia)})`;
    const rodape = document.querySelector(`#tabela-escala tfoot th[data-dia="${dia}"]`);
    if (rodape) {
      rodape.textContent = `${total}/${minimo}`;
      rodape.classList.toggle("abaixo", total < minimo);
    }
  }
}

function mostrarPontos() {
  for (const elemento of document.querySelectorAll(".marcado")) {
    elemento.classList.remove("marcado");
  }
  for (const ponto of estado.pontos) {
    if (ponto.data && ponto.colaborador) {
      const celula = document.querySelector(
        `button.celula[data-dia="${ponto.data}"][data-colaborador="${ponto.colaborador}"]`
      );
      if (celula) celula.classList.add("marcado");
    } else if (ponto.data) {
      const cabecalho = document.querySelector(`th.dia[data-dia="${ponto.data}"]`);
      if (cabecalho) cabecalho.classList.add("marcado");
    } else if (ponto.colaborador) {
      const linha = document.querySelector(
        `tr[data-colaborador="${ponto.colaborador}"] > th.colaborador`
      );
      if (linha) linha.classList.add("marcado");
    }
  }

  const lista = document.getElementById("lista-pontos");
  const contador = document.getElementById("contador-pontos");
  lista.textContent = "";

  if (estado.pontos.length === 0) {
    contador.textContent = estado.alterado ? "não verificado" : "nenhum";
    const item = document.createElement("li");
    item.className = "vazio";
    item.textContent = estado.alterado
      ? "A escala foi alterada. Clique em Verificar para recalcular os pontos de atenção."
      : "Nenhum ponto de atenção.";
    lista.appendChild(item);
    return;
  }

  contador.textContent = `${estado.pontos.length}`;
  for (const ponto of estado.pontos) {
    const item = document.createElement("li");
    const tipo = document.createElement("strong");
    tipo.textContent = ponto.tipo;
    const quando = document.createElement("span");
    quando.className = "quando";
    quando.textContent = [
      ponto.data ? formatarData(ponto.data) : "no período",
      ponto.colaborador || "",
    ]
      .filter(Boolean)
      .join(" · ");
    const mensagem = document.createElement("p");
    mensagem.textContent = ponto.mensagem;
    item.append(tipo, quando, mensagem);
    lista.appendChild(item);
  }
}

async function carregarColaboradores() {
  estado.colaboradores = await pedir("GET", "/api/colaboradores");
}

async function carregarEscala() {
  try {
    const escala = await pedir("GET", "/api/escala");
    estado.trabalham = new Map(
      Object.entries(escala.trabalham || {}).map(([dia, ids]) => [dia, new Set(ids)])
    );
  } catch (erro) {
    if (erro.codigo !== "ESCALA_NAO_ENCONTRADA") throw erro;
    estado.trabalham = new Map();
    avisar("Nenhuma escala salva ainda. Monte a grade e clique em Salvar.", false);
  }
}

async function salvar() {
  try {
    await pedir("POST", "/api/escala", escalaAtual());
    estado.alterado = false;
    avisar("Escala salva em saida/escala.json.", false);
    mostrarPontos();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function verificar() {
  try {
    estado.pontos = (await pedir("POST", "/api/escala/verificar", escalaAtual())) || [];
    estado.alterado = false;
    avisar("");
    pintar();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function cadastrar(evento) {
  evento.preventDefault();
  const dados = Object.fromEntries(new FormData(evento.target).entries());
  try {
    await pedir("POST", "/api/colaboradores", dados);
    evento.target.reset();
    evento.target.classList.add("oculto");
    avisar("Colaborador cadastrado.", false);
    await carregarColaboradores();
    desenharColaboradores();
    desenharGrade();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function iniciar() {
  try {
    const contexto = await pedir("GET", "/api/contexto");
    estado.loja = contexto.loja;
    estado.inicio = contexto.periodo.inicio;
    estado.fim = contexto.periodo.fim;
    estado.cobertura = contexto.cobertura;
    document.getElementById("subtitulo").textContent =
      `${estado.loja.nome} (${estado.loja.id}) · ` +
      `${formatarData(estado.inicio)} a ${formatarData(estado.fim)}`;

    await carregarColaboradores();
    await carregarEscala();
    desenharColaboradores();
    desenharGrade();
  } catch (erro) {
    avisar(erro.message);
  }
}

document.getElementById("botao-form").addEventListener("click", () => {
  document.getElementById("form-colaborador").classList.toggle("oculto");
});
document.getElementById("form-colaborador").addEventListener("submit", cadastrar);
document.getElementById("botao-salvar").addEventListener("click", salvar);
document.getElementById("botao-verificar").addEventListener("click", verificar);

iniciar();
