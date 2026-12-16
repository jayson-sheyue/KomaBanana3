/* Lightweight native disclosures. Controllers keep owning every existing action and save. */
(() => {
  function setupWorkspace(root) {
    const menus = [...root.querySelectorAll('.studio-menu')];
    const close = (menu, restoreFocus = false) => {
      menu.open = false;
      if (restoreFocus) menu.querySelector('summary')?.focus();
    };
    for (const menu of menus) {
      menu.addEventListener('toggle', () => {
        if (menu.open) menus.filter(other => other !== menu && other.open).forEach(other => close(other));
      });
    }
    root.addEventListener('click', event => {
      for (const menu of menus) {
        if (!menu.open) continue;
        if (!menu.contains(event.target)) close(menu);
        // A controller may disable its button before this click bubbles up.
        else if (event.target.closest('button')) close(menu);
      }
    });
    root.addEventListener('keydown', event => {
      if (event.key !== 'Escape') return;
      const open = menus.filter(menu => menu.open);
      if (open.length) { open.forEach(menu => close(menu, true)); event.preventDefault(); }
    });
    root.getElementById('manageCastBtn')?.addEventListener('click', () => root.querySelector('[data-editor-tab="bible"]')?.click());
    const describeSelect = select => {
      const option = select.selectedOptions?.[0];
      if (option) select.title = option.title || option.textContent;
    };
    root.querySelectorAll('select').forEach(select => {
      select.addEventListener('change', () => describeSelect(select));
      if (typeof MutationObserver !== 'undefined') new MutationObserver(() => describeSelect(select)).observe(select, {childList:true});
      describeSelect(select);
    });
  }
  if (typeof module !== 'undefined') module.exports = {setupWorkspace};
  if (typeof document !== 'undefined') setupWorkspace(document);
})();
