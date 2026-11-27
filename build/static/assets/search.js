(function () {
  'use strict';
  var form = document.getElementById('search-form');
  var input = document.getElementById('q');
  var out = document.getElementById('results');
  var status = document.getElementById('status');
  var home = document.getElementById('home-extra');
  var PAGE = 30;
  var data = null, shown = 0, current = [];

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  var load = fetch('data/index.json')
    .then(function (r) { return r.json(); })
    .then(function (j) {
      data = j.r.map(function (r) {
        return {
          t: r[0], tr: r[1], v: j.v[r[2]], s: r[3], en: r[4],
          kt: Chillu.searchKey(r[0]), ktr: (r[1] || '').toLowerCase(), ken: (r[4] || '').toLowerCase()
        };
      });
      return data;
    });

  function score(item, q) {
    // Same ranking as the original demo: exact 100, prefix 50, contains 20.
    var best = 0, fields = [item.kt, item.ktr, item.ken];
    for (var i = 0; i < fields.length; i++) {
      var f = fields[i];
      if (!f) continue;
      if (f === q) return 100;
      if (best < 50 && f.indexOf(q) === 0) best = 50;
      else if (best < 20 && f.indexOf(q) > 0) best = 20;
    }
    return best;
  }

  function search(q) {
    var res = [];
    for (var i = 0; i < data.length; i++) {
      var sc = score(data[i], q);
      if (sc > 0) res.push({ i: data[i], sc: sc });
    }
    res.sort(function (a, b) {
      return (b.sc - a.sc) || ((b.i.s ? 1 : 0) - (a.i.s ? 1 : 0)) ||
        (a.i.t.length - b.i.t.length) || (a.i.t < b.i.t ? -1 : a.i.t > b.i.t ? 1 : 0);
    });
    return res.map(function (r) { return r.i; });
  }

  function row(it) {
    var en = it.en ? '<span class="en">' + esc(it.en) + '</span>' : '';
    var vol = '<span class="vol">' + esc(it.v.replace('വാല്യം - ', 'വാ. ')) + '</span>';
    if (it.s) {
      return '<li><a class="hit" href="a/' + it.s + '.html">' + vol +
        '<span class="tt">' + esc(it.t) + en + '</span></a></li>';
    }
    return '<li><div class="hit missing" title="ഈ ലേഖനത്തിന്റെ ഉള്ളടക്കം ബാക്കപ്പിൽ ലഭ്യമല്ല">' + vol +
      '<span class="tt">' + esc(it.t) + en + '<small>ലേഖനം ലഭ്യമല്ല</small></span></div></li>';
  }

  function renderMore() {
    var html = '';
    var end = Math.min(shown + PAGE, current.length);
    for (var i = shown; i < end; i++) html += row(current[i]);
    shown = end;
    var list = out.querySelector('ul');
    list.insertAdjacentHTML('beforeend', html);
    var more = out.querySelector('.more');
    if (more) more.remove();
    if (shown < current.length) {
      out.insertAdjacentHTML('beforeend', '<button type="button" class="more">കൂടുതൽ കാണിക്കുക (' +
        (current.length - shown) + ')</button>');
    }
  }

  function run(raw, push) {
    var q = Chillu.searchKey(raw);
    if (push !== false) {
      var url = q ? '?q=' + encodeURIComponent(raw.trim()) : location.pathname;
      history.replaceState(null, '', url);
    }
    if (!q) {
      out.innerHTML = '';
      status.textContent = '';
      if (home) home.hidden = false;
      return;
    }
    if (home) home.hidden = true;
    status.textContent = 'തിരയുന്നു…';
    load.then(function () {
      if (Chillu.searchKey(input.value) !== q) return; // a newer query is pending
      current = search(q);
      shown = 0;
      out.innerHTML = '<ul class="hits"></ul>';
      if (!current.length) {
        status.textContent = '“' + raw.trim() + '” എന്നതിനു വേണ്ടിയുള്ള തിരച്ചിലിൽ ഒന്നും കണ്ടെത്താനായില്ല';
        return;
      }
      status.textContent = current.length + ' ഫലങ്ങൾ';
      renderMore();
    });
  }

  var timer = null;
  input.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { run(input.value); }, 180);
  });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    clearTimeout(timer);
    var q = Chillu.searchKey(input.value);
    // Enter on an exact title opens the article directly.
    load.then(function () {
      var hit = data.filter(function (d) { return d.s && (d.kt === q || d.ktr === q); })[0];
      if (hit) location.href = 'a/' + hit.s + '.html';
      else run(input.value);
    });
  });
  out.addEventListener('click', function (e) {
    if (e.target.classList.contains('more')) renderMore();
  });

  var rnd = document.getElementById('random');
  if (rnd) rnd.addEventListener('click', function (e) {
    e.preventDefault();
    load.then(function () {
      var withPage = data.filter(function (d) { return d.s; });
      location.href = 'a/' + withPage[Math.floor(Math.random() * withPage.length)].s + '.html';
    });
  });

  // ?q=…  search;  ?title=…  old MediaWiki style link -> article if we have it.
  var params = new URLSearchParams(location.search);
  var title = params.get('title');
  if (title) {
    var k = Chillu.searchKey(title.replace(/_/g, ' '));
    load.then(function () {
      var hit = data.filter(function (d) { return d.s && d.kt === k; })[0];
      if (hit) location.replace('a/' + hit.s + '.html');
      else { input.value = title.replace(/_/g, ' '); run(input.value); }
    });
  } else if (params.get('q')) {
    input.value = params.get('q');
    run(input.value, false);
  }
})();
