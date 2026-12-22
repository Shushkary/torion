(() => {
  const mobile = window.matchMedia('(max-width: 760px)');
  document.querySelectorAll('[data-admin-logo]').forEach((logo) => {
    let taps = 0;
    let resetTimer;
    logo.addEventListener('click', (event) => {
      if (!mobile.matches) return;
      event.preventDefault();
      taps += 1;
      clearTimeout(resetTimer);
      resetTimer = setTimeout(() => { taps = 0; }, 1800);
      if (taps === 5) location.assign('/admin/surveys.html');
    });
  });
})();
