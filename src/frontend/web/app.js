const KIND = {genres:'Gen', themes:'Temă', tone:'Ton', style:'Stil', pace:'Ritm',
  setting:'Decor', audience:'Public', keywords:'Cuvinte-cheie'};
const $ = (s, r = document) => r.querySelector(s);

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') e.className = v;
    else if (k === 'style') e.style.cssText = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) {
    if (c == null || c === false) continue;
    e.append(c.nodeType ? c : document.createTextNode(c));
  }
  return e;
}

async function api(path, params = {}) {
  const u = new URL(path, location.origin);
  Object.entries(params).forEach(([k, v]) => u.searchParams.set(k, v));
  const r = await fetch(u);
  if (!r.ok) {
    const d = await r.json().catch(() => ({}));
    throw new Error(d.detail || r.statusText);
  }
  return r.json();
}

/* ---------- carduri și rânduri ---------- */
function card(m) {
  const n = (m.shared || []).length;
  const sharedVals = new Set((m.shared || []).map(s => s.value));
  const chips = [
    ...(m.shared || []).map(s => el('span', {class: 'x s', title: KIND[s.kind]}, s.value)),
    ...(m.genres || []).filter(g => !sharedVals.has(g)).slice(0, n ? 1 : 3).map(g => el('span', {class: 'x'}, g)),
  ];
  const badge = m.cold_item ? el('span', {class: 'badge cold'}, '0 ratinguri')
              : n ? el('span', {class: 'badge'}, `${n} în comun`) : null;
  const reasons = [];
  if (m.cold_item) reasons.push('Fără ratinguri: recomandat doar pe baza conținutului.');
  if (m.fans) reasons.push(`${m.fans.liked} din ${m.fans.of} utilizatori care au iubit filmul sursă au apreciat și acest film.`);
  const meta = [m.year, m.avg != null ? `★ ${m.avg.toFixed(2)}` : null,
                m.n_ratings ? `${m.n_ratings} ratinguri` : null].filter(Boolean).join(' · ');
  return el('article', {class: 'c'},
    el('div', {class: 'p'}, el('img', {src: m.poster, alt: 'Poster ' + m.title, loading: 'lazy'}), badge),
    el('h3', {}, m.title),
    el('div', {class: 'meta'}, meta),
    el('div', {class: 'ch'}, chips),
    reasons.map(t => el('div', {class: 'why'}, t)));
}

function popularCard(m) {
  const w = m.avg ? Math.round(m.avg / 5 * 100) : 0;
  return el('article', {class: 'c'},
    el('div', {class: 'p'}, el('img', {src: m.poster, alt: 'Poster ' + m.title, loading: 'lazy'})),
    el('h3', {}, m.title),
    el('div', {class: 'meta'}, [m.year, m.n_ratings ? `${m.n_ratings} ratinguri` : null].filter(Boolean).join(' · ')),
    m.avg != null ? [el('div', {class: 'meta'}, `★ ${m.avg.toFixed(2)} din 5`),
                     el('div', {class: 'bar'}, el('i', {style: `width:${w}%`}))] : null);
}

function row(title, subtitle, movies, cardFn = card) {
  const track = el('div', {class: 'row', tabindex: '0'}, movies.map(cardFn));
  const arrow = (txt, dir, label) => el('button', {type: 'button', 'aria-label': label,
    onclick: () => track.scrollBy({left: dir * track.clientWidth * 0.8, behavior: 'smooth'})}, txt);
  return el('section', {},
    el('div', {class: 'rt'}, el('h2', {}, title), el('span', {}, subtitle),
      el('div', {class: 'arrows'}, arrow('‹', -1, 'Înapoi'), arrow('›', 1, 'Înainte'))),
    track);
}

const setBg = (id, url) => { $(id).style.backgroundImage = url ? `url("${url}")` : ''; };
const loading = (box) => box.replaceChildren(el('div', {class: 'msg'}, 'Se generează recomandările…'));
const failed = (box, e) => box.replaceChildren(el('div', {class: 'msg err'}, 'Eroare: ' + e.message));

/* ---------- tab-uri ---------- */
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => {
  document.querySelectorAll('.tab').forEach(x => {
    const on = x === t; x.classList.toggle('on', on); x.setAttribute('aria-selected', on);
  });
  $('#view-user').hidden = t.dataset.view !== 'user';
  $('#view-similar').hidden = t.dataset.view !== 'similar';
}));

/* ---------- pentru tine ---------- */
const NEW_USER = 'utilizator-nou-demo';
$('#ucount').addEventListener('input', e => $('#ucount-out').textContent = e.target.value);

async function runUser() {
  const uid = $('#uid').value.trim();
  const box = $('#rows-user');
  loading(box);
  try {
    const d = await api('/api/user', {user_id: uid, count: $('#ucount').value});
    const s = $('#user-summary');
    if (d.strategy === 'personalized') {
      const u = d.user;
      setBg('#user-bg', u.favorites[0] && u.favorites[0].poster);
      s.replaceChildren(
        el('div', {class: 'lab'}, 'Hibrid · filtrare colaborativă + conținut'),
        el('h1', {}, `Utilizatorul ${u.id}`),
        el('div', {class: 'sub'}, `${u.n_ratings} ratinguri · medie ${u.avg} · apreciază ${u.top_genres.join(', ')}`),
        el('div', {class: 'favs'}, u.favorites.map(f => el('div', {class: 'fav'},
          el('img', {src: f.poster, alt: f.title}), `${f.title} · ${f.rating}★`))));
    } else {
      setBg('#user-bg', d.rows[0].movies[0] && d.rows[0].movies[0].poster);
      s.replaceChildren(
        el('div', {class: 'lab'}, 'User cold-start'),
        el('h1', {}, 'Utilizator nou'),
        el('div', {class: 'sub'}, `ID „${d.user.id}" nu are istoric. Nu putem personaliza, deci arătăm filmele populare și bine cotate.`));
    }
    box.replaceChildren(...d.rows.map(r => row(r.title, r.subtitle, r.movies, r.kind === 'popular' ? popularCard : card)));
  } catch (e) { failed(box, e); }
}
$('#form-user').addEventListener('submit', e => { e.preventDefault(); runUser(); });

function userPills(users) {
  const box = $('#user-pills');
  const all = [...users.map(u => ({id: u.id, label: u.id})), {id: NEW_USER, label: 'Utilizator nou'}];
  box.replaceChildren(...all.map(u => el('button', {type: 'button', class: 'pill', title: u.id,
    onclick: () => { $('#uid').value = u.id; box.querySelectorAll('.pill').forEach(p => p.classList.toggle('on', p === ev(u))); runUser(); }}, u.label)));
  function ev(u) { return [...box.children].find(b => b.title === u.id); }
}

/* ---------- filme similare ---------- */
let source = null, timer = null;
$('#scount').addEventListener('input', e => $('#scount-out').textContent = e.target.value);

const sug = $('#sug'), q = $('#q');
function hideSug() { sug.hidden = true; q.setAttribute('aria-expanded', 'false'); }
function pick(m) { source = m; q.value = m.title; hideSug(); }
q.addEventListener('input', () => {
  source = null; clearTimeout(timer);
  const v = q.value.trim();
  if (!v) return hideSug();
  timer = setTimeout(async () => {
    const hits = await api('/api/search', {q: v}).catch(() => []);
    sug.replaceChildren(...hits.map(m => el('li', {role: 'option', onclick: () => pick(m)},
      m.year ? `${m.title}` : m.title)));
    sug.hidden = !hits.length; q.setAttribute('aria-expanded', String(!!hits.length));
    sug._hits = hits;
  }, 180);
});
document.addEventListener('click', e => { if (!e.target.closest('.combo')) hideSug(); });

async function runSimilar() {
  const box = $('#rows-sim');
  if (!source && sug._hits && sug._hits.length) pick(sug._hits[0]);
  if (!source) return failed(box, new Error('Alege un film din listă.'));
  loading(box);
  try {
    const d = await api('/api/similar', {movie_id: source.movieId, count: $('#scount').value,
                                         only_unrated: $('#unrated').checked});
    const s = d.source;
    setBg('#sim-bg', s.poster);
    $('#sim-summary').replaceChildren(
      el('div', {class: 'lab'}, 'Content-based · item cold-start'),
      el('h1', {}, s.title),
      el('div', {class: 'sub'}, [s.year, s.n_ratings ? `${s.n_ratings} ratinguri` : 'fără ratinguri'].filter(Boolean).join(' · ')),
      el('div', {class: 'attrs'},
        Object.entries(s.attrs).filter(([, v]) => v.length).map(([k, v]) =>
          el('div', {class: 'grp'}, el('small', {}, KIND[k]), v.slice(0, 6).map(t => el('span', {class: 'x'}, t))))));
    const title = $('#unrated').checked ? 'Fără niciun rating, recomandate doar pe conținut' : `Cele mai apropiate de ${s.title}`;
    box.replaceChildren(d.results.length
      ? row(title, 'după atributele comune (evidențiate)', d.results)
      : el('div', {class: 'msg'}, 'Nu am găsit rezultate cu aceste filtre.'));
  } catch (e) { failed(box, e); }
}
$('#form-sim').addEventListener('submit', e => { e.preventDefault(); runSimilar(); });

/* ---------- pornire ---------- */
(async () => {
  const ex = await api('/api/examples').catch(() => ({users: [{id: '173499'}], movies: []}));
  userPills(ex.users);
  const mp = $('#movie-pills');
  [...ex.movies.slice(0, 4), ...ex.cold_movies.slice(0, 2)].forEach(m => mp.append(
    el('button', {type: 'button', class: 'pill', onclick: () => { pick({movieId: m.id, title: m.title}); runSimilar(); }}, m.title)));
  if (ex.users[0]) $('#uid').value = ex.users[0].id;
  runUser();
})();