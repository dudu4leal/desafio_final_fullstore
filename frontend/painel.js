const SIGLAS = ["dom", "seg", "ter", "qua", "qui", "sex", "sab"];

const estado = { inicio: null, fim: null, colaboradores: [], trabalham: new Map(), feriados: new Set() };

async function api(rota) {
  const resposta = await fetch(rota);
  const texto = await resposta.text();
  const conteudo = texto ? JSON.parse(texto) : null;
  if (!resposta.ok) {
    const erro = (conteudo && conteudo.error) || {};
    const falha = new Error(erro.detail || `HTTP ${resposta.status}`);
    falha.codigo = erro.code;
    throw falha;
  }
  return conteudo ? conteudo.data : null;
}

const iso = (dia) => dia.toISOString().slice(0, 10);
const diaMes = (dataIso) => {
  const [, mes, dia] = dataIso.split("-");
  return `${dia}/${mes}`;
};

function datasDoPeriodo() {
  const lista = [];
  const fim = new Date(`${estado.fim}T00:00:00Z`);
  for (let dia = new Date(`${estado.inicio}T00:00:00Z`); dia <= fim; dia.setUTCDate(dia.getUTCDate() + 1)) {
    lista.push(new Date(dia));
  }
  return lista;
}

function desenharGrade() {
  const tabela = document.getElementById("tabela-painel");
  tabela.textContent = "";
  const datas = datasDoPeriodo();

  const thead = document.createElement("thead");
  const linha = document.createElement("tr");
  const canto = document.createElement("th");
  canto.className = "colaborador";
  canto.textContent = "Pessoa";
  linha.appendChild(canto);
  for (const dia of datas) {
    const th = document.createElement("th");
    th.className = "dia";
    if (estado.feriados.has(iso(dia))) th.classList.add("fim-de-semana");
    th.innerHTML = `<span class="numero">${dia.getUTCDate()}</span><span class="sigla">${SIGLAS[dia.getUTCDay()]}</span>`;
    linha.appendChild(th);
  }
  thead.appendChild(linha);
  tabela.appendChild(thead);

  const corpo = document.createElement("tbody");
  for (const pessoa of estado.colaboradores) {
    const tr = document.createElement("tr");
    const nome = document.createElement("th");
    nome.className = "colaborador";
    nome.textContent = pessoa.nome;
    tr.appendChild(nome);
    for (const dia of datas) {
      const celula = document.createElement("td");
      const trabalha = (estado.trabalham.get(iso(dia)) || new Set()).has(pessoa.id);
      const marca = document.createElement("span");
      marca.className = trabalha ? "celula trabalha" : "celula";
      if (trabalha) marca.textContent = "•";
      celula.appendChild(marca);
      tr.appendChild(celula);
    }
    corpo.appendChild(tr);
  }
  tabela.appendChild(corpo);
}

function desenharResumo() {
  const corpo = document.querySelector("#tabela-resumo tbody");
  corpo.textContent = "";
  const domingos = datasDoPeriodo().filter((dia) => dia.getUTCDay() === 0).map(iso);
  for (const pessoa of estado.colaboradores) {
    const trabalhou = [...estado.trabalham.entries()]
      .filter(([, ids]) => ids.includes(pessoa.id))
      .map(([dia]) => dia);
    const folgasDeDomingo = domingos.filter((dia) => !trabalhou.includes(dia)).length;
    const tr = document.createElement("tr");
    for (const valor of [pessoa.nome, String(trabalhou.length), String(folgasDeDomingo)]) {
      const td = document.createElement("td");
      td.textContent = valor;
      tr.appendChild(td);
    }
    corpo.appendChild(tr);
  }
}

async function iniciar() {
  const subtitulo = document.getElementById("subtitulo");
  try {
    const contexto = await api("/api/contexto");
    estado.inicio = contexto.periodo.inicio;
    estado.fim = contexto.periodo.fim;
    estado.feriados = new Set((contexto.feriados || []).map((f) => f.data));
    subtitulo.textContent =
      `${contexto.loja.nome} · ${diaMes(estado.inicio)} a ${diaMes(estado.fim)}`;
    document.getElementById("aviso-feriado").textContent = estado.feriados.size
      ? `feriado: ${[...estado.feriados].map(diaMes).join(", ")}`
      : "sem feriado";

    estado.colaboradores = await api("/api/colaboradores");
    try {
      const escala = await api("/api/escala");
      estado.trabalham = new Map(
        Object.entries(escala.trabalham || {}).map(([dia, ids]) => [dia, new Set(ids)])
      );
    } catch (erro) {
      if (erro.codigo !== "ESCALA_NAO_ENCONTRADA") throw erro;
      estado.trabalham = new Map();
      subtitulo.textContent = "Nenhuma escala publicada ainda.";
      document.getElementById("tabela-painel").textContent = "";
      return;
    }
    desenharGrade();
    desenharResumo();
  } catch (erro) {
    subtitulo.textContent = erro.message;
  }
}

iniciar();
