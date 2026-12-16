(function () {
  var input = document.getElementById('org-zh-search');
  var box = document.getElementById('org-zh-search-results');
  if (!input || !box) return;

  var indexData = null;
  var loading = false;
  var activeIdx = -1;

  function loadIndex(cb) {
    if (indexData) { cb(indexData); return; }
    if (loading) return;
    loading = true;
    fetch('search-index.json')
      .then(function (r) { return r.json(); })
      .then(function (data) {
        indexData = data;
        loading = false;
        cb(data);
      })
      .catch(function () {
        loading = false;
      });
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function render(query) {
    var q = query.trim().toLowerCase();
    if (!q) {
      box.style.display = 'none';
      box.innerHTML = '';
      activeIdx = -1;
      return;
    }
    loadIndex(function (items) {
      var terms = q.split(/\s+/).filter(Boolean);
      var matches = [];
      for (var i = 0; i < items.length; i++) {
        var it = items[i];
        var hay = (it.title + ' ' + it.en + ' ' + (it.headings || '')).toLowerCase();
        var ok = true;
        for (var t = 0; t < terms.length; t++) {
          if (hay.indexOf(terms[t]) === -1) { ok = false; break; }
        }
        if (ok) {
          var score = (it.title.toLowerCase().indexOf(q) !== -1 ? 3 : 0) +
                      (it.en.toLowerCase().indexOf(q) !== -1 ? 2 : 0) + 1;
          matches.push({ item: it, score: score });
        }
      }
      matches.sort(function (a, b) { return b.score - a.score; });
      matches = matches.slice(0, 15);
      activeIdx = -1;

      if (matches.length === 0) {
        box.innerHTML = '<div class="sr-empty">未找到匹配章节</div>';
      } else {
        box.innerHTML = matches.map(function (m) {
          var it = m.item;
          return '<a href="' + escapeHtml(it.href) + '">' +
            '<span class="sr-title">' + escapeHtml(it.title) + '</span>' +
            '<span class="sr-meta">' + escapeHtml(it.en) + '</span>' +
            '</a>';
        }).join('');
      }
      box.style.display = 'block';
    });
  }

  input.addEventListener('focus', function () {
    loadIndex(function () {});
    if (input.value.trim()) render(input.value);
  });

  input.addEventListener('input', function () {
    render(input.value);
  });

  input.addEventListener('keydown', function (e) {
    var links = box.querySelectorAll('a');
    if (e.key === 'Escape') {
      box.style.display = 'none';
      input.blur();
      return;
    }
    if (!links.length) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      activeIdx = (activeIdx + 1) % links.length;
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      activeIdx = (activeIdx - 1 + links.length) % links.length;
    } else if (e.key === 'Enter' && activeIdx >= 0) {
      e.preventDefault();
      window.location.href = links[activeIdx].getAttribute('href');
      return;
    } else {
      return;
    }
    for (var i = 0; i < links.length; i++) {
      links[i].classList.toggle('active', i === activeIdx);
    }
    links[activeIdx].scrollIntoView({ block: 'nearest' });
  });

  document.addEventListener('click', function (e) {
    if (!box.contains(e.target) && e.target !== input) {
      box.style.display = 'none';
    }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey) {
      var tag = (document.activeElement && document.activeElement.tagName) || '';
      if (tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'SELECT') {
        e.preventDefault();
        input.focus();
      }
    }
  });
})();
