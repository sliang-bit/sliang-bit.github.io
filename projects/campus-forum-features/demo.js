// Small demos for this page, written from scratch. Topics are made up.
(function () {
  const topics = [
    { title: t('Exam 2 review session notes'), votes: 9, posts: 6, views: 120, hours: 30 },
    { title: t('Does step 3 of the build fail for anyone else?'), votes: 3, posts: 22, views: 85, hours: 2 },
    { title: t('Welcome and introductions'), votes: 4, posts: 8, views: 160, hours: 240 },
    { title: t('Where do I submit the form?'), votes: 0, posts: 2, views: 12, hours: 0.5 },
  ];
  const heat = topic => topic.views + 5 * topic.posts + 20 * topic.votes + 100 * Math.max(0.5, 1 - topic.hours / 168);
  const order = {
    heat: (a, b) => heat(b) - heat(a),
    recent: (a, b) => a.hours - b.hours,
    votes: (a, b) => b.votes - a.votes,
    views: (a, b) => b.views - a.views,
  };
  const ago = h => h < 1 ? t('{0} min ago', h * 60) : h < 48 ? t('{0} hours ago', h) : t('{0} days ago', h / 24);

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
    [...topics].sort(order[sort]).forEach((topic) => {
      const row = body.insertRow();
      cell(row, topic.title);
      const vote = document.createElement('button');
      vote.type = 'button';
      vote.className = 'vote';
      vote.textContent = `▲ ${topic.votes}`;
      vote.setAttribute('aria-label', t('Upvote {0}, now {1}', topic.title, topic.votes));
      vote.addEventListener('click', () => { topic.votes += 1; render(topic); });
      cell(row, vote);
      cell(row, topic.posts);
      cell(row, topic.views);
      cell(row, ago(topic.hours));
      const bar = document.createElement('span');
      bar.className = 'bar';
      bar.style.width = `${120 * heat(topic) / max}px`;
      cell(row, bar).append(Math.round(heat(topic)));
      if (topic === focusTopic) vote.focus();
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
    trBtn.textContent = trText.hidden ? t('Show translation') : t('Hide translation');
  });
})();
