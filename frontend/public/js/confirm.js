document.addEventListener('submit', (event) => {
  const form = event.target.closest('form[data-konfirmasi]');
  if (!form) {
    return;
  }
  const message = form.getAttribute('data-konfirmasi') || 'Apakah kamu yakin?';
  if (!window.confirm(message)) {
    event.preventDefault();
  }
});
