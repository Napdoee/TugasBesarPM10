'use strict';

document.addEventListener('DOMContentLoaded', () => {
  if (!window.twe || typeof window.twe.initTWE !== 'function') return;
  const { Collapse, Ripple, Dropdown, Modal, Tooltip } = window.twe;
  const components = {};
  if (Collapse) components.Collapse = Collapse;
  if (Ripple) components.Ripple = Ripple;
  if (Dropdown) components.Dropdown = Dropdown;
  if (Modal) components.Modal = Modal;
  if (Tooltip) components.Tooltip = Tooltip;
  window.twe.initTWE(components, { allowReinits: true });
});
