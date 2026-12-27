// Small demos for this page, written from scratch. Topics are made up.
(function () {
  const topics = [
    { title: 'Exam 2 review session notes', votes: 9, posts: 6, views: 120, hours: 30 },
    { title: 'Does step 3 of the build fail for anyone else?', votes: 3, posts: 22, views: 85, hours: 2 },
    { title: 'Welcome and introductions', votes: 4, posts: 8, views: 160, hours: 240 },
    { title: 'Where do I submit the form?', votes: 0, posts: 2, views: 12, hours: 0.5 },
  ];
  const heat = t => t.views + 5 * t.posts + 20 * t.votes + 100 * Math.max(0.5, 1 - t.hours / 168);
  const order = {
    heat: (a, b) => heat(b) - heat(a),
    recent: (a, b) => a.hours - b.hours,
    votes: (a, b) => b.votes - a.votes,
    views: (a, b) => b.views - a.views,
  };
  const ago = h => h < 1 ? `${h * 60} min ago` : h < 48 ? `${h} hours ago` : `${h / 24} days ago`;

  let sort = 'heat';
  const body = document.querySelector('#topics tbody');
  const buttons = document.querySelectorAll('.sorts [data-sort]');

  function cell(row, content) {
    const td = row.insertCell();
    td.append(content);
    return td;
  }

  function render(focusTopic) {
    const max = Math.max(...topics.map(heat));
    body.replaceChildren();
    [...topics].sort(order[sort]).forEach((t) => {
      const row = body.insertRow();
      cell(row, t.title);
      const vote = document.createElement('button');
      vote.type = 'button';
      vote.className = 'vote';
      vote.textContent = `▲ ${t.votes}`;
      vote.setAttribute('aria-label', `Upvote ${t.title}, now ${t.votes}`);
      vote.addEventListener('click', () => { t.votes += 1; render(t); });
      cell(row, vote);
      cell(row, t.posts);
      cell(row, t.views);
      cell(row, ago(t.hours));
      const bar = document.createElement('span');
      bar.className = 'bar';
      bar.style.width = `${120 * heat(t) / max}px`;
      cell(row, bar).append(Math.round(heat(t)));
      if (t === focusTopic) vote.focus();
    });
  }

  buttons.forEach(b => b.addEventListener('click', () => {
    sort = b.dataset.sort;
    buttons.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    render();
  }));
  render();

  const trBtn = document.getElementById('tr-btn');
  const trText = document.getElementById('tr-text');
  trBtn.addEventListener('click', () => {
    trText.hidden = !trText.hidden;
    trBtn.setAttribute('aria-expanded', String(!trText.hidden));
    trBtn.textContent = trText.hidden ? 'Show translation' : 'Hide translation';
  });
})();
