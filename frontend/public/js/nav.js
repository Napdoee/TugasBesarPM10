'use strict';

document.addEventListener('DOMContentLoaded', () => {
  const drawer = document.getElementById('admin-sidebar');
  const backdrop = document.getElementById('admin-backdrop');
  const openBtn = document.getElementById('admin-drawer-open');
  const closeBtn = document.getElementById('admin-drawer-close');

  if (drawer && backdrop && openBtn) {
    function openDrawer() {
      drawer.setAttribute('data-open', 'true');
      backdrop.classList.remove('hidden');
      openBtn.setAttribute('aria-expanded', 'true');
      document.body.classList.add('overflow-hidden', 'lg:overflow-auto');
    }
    function closeDrawer() {
      drawer.removeAttribute('data-open');
      backdrop.classList.add('hidden');
      openBtn.setAttribute('aria-expanded', 'false');
      document.body.classList.remove('overflow-hidden', 'lg:overflow-auto');
    }

    openBtn.addEventListener('click', openDrawer);
    if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
    backdrop.addEventListener('click', closeDrawer);
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && drawer.getAttribute('data-open') === 'true') {
        closeDrawer();
      }
    });
  }

  const navToggle = document.getElementById('kelas-nav-toggle');
  const navMenu = document.getElementById('navbarKelas');
  if (navToggle && navMenu) {
    navToggle.addEventListener('click', () => {
      const hidden = navMenu.classList.toggle('hidden');
      navToggle.setAttribute('aria-expanded', hidden ? 'false' : 'true');
    });
  }
});
