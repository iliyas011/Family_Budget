(() => {
  const sidebar = document.querySelector('.app-sidebar');
  const header = document.querySelector('header .bar-in');
  const menu = document.createElement('button');
  menu.type = 'button'; menu.className = 'mobile-menu'; menu.textContent = '☰';
  menu.setAttribute('aria-label', 'Open navigation');
  menu.setAttribute('aria-controls', 'mobile-sidebar');
  menu.setAttribute('aria-expanded', 'false');
  sidebar.id = 'mobile-sidebar';
  header.prepend(menu);
  const backdrop = document.createElement('button');
  backdrop.type = 'button'; backdrop.className = 'sidebar-backdrop';
  backdrop.setAttribute('aria-label', 'Close navigation');
  document.body.append(backdrop);
  const closeMenu = () => {
    document.body.classList.remove('menu-open');
    menu.setAttribute('aria-expanded', 'false');
    menu.setAttribute('aria-label', 'Open navigation');
  };
  menu.addEventListener('click', () => {
    const open = document.body.classList.toggle('menu-open');
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  });
  backdrop.addEventListener('click', closeMenu);
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); });
  const links = [...document.querySelectorAll('.side-link')];
  const filterForm = document.querySelector('#report-filters');
  const kindSelect = filterForm?.elements.namedItem('kind');
  const applyFilter = () => filterForm?.requestSubmit();
  links.forEach(link => link.addEventListener('click', () => {
    closeMenu();
    links.forEach(item => item.classList.toggle('active', item === link));
    if (link.dataset.kind && kindSelect) {
      kindSelect.value = link.dataset.kind;
      applyFilter();
    } else if (link.getAttribute('href') === '#transactions' && kindSelect) {
      kindSelect.value = '';
      applyFilter();
    }
  }));
  const targets = links.map(link => document.querySelector(link.getAttribute('href'))).filter(Boolean);
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      const visible = entries.filter(entry => entry.isIntersecting).sort((a,b) => b.intersectionRatio-a.intersectionRatio)[0];
      if (!visible) return;
      const active = links.find(link => link.getAttribute('href') === `#${visible.target.id}`);
      if (active && !active.dataset.kind) {
        links.forEach(link => link.classList.toggle('active', link === active));
      }
    }, { rootMargin: '-18% 0px -68% 0px', threshold: [0, .15, .4] });
    [...new Set(targets)].forEach(target => observer.observe(target));
  }
})();
