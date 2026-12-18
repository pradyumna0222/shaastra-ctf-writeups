// Shared light/dark switch. Include in <head> (synchronously) so there is no flash. The choice is stored
// under localStorage "theme" ("light" | "dark"); with nothing stored, the OS preference applies (see theme.css).
(function () {
  var K = 'theme', root = document.documentElement;
  function apply(v) { if (v === 'light' || v === 'dark') root.setAttribute('data-theme', v); else root.removeAttribute('data-theme'); }
  function current() { return root.getAttribute('data-theme') || (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'); }
  try { apply(localStorage.getItem(K)); } catch (e) {}
  addEventListener('DOMContentLoaded', function () {
    var b = document.createElement('button');
    b.className = 'theme-toggle'; b.type = 'button'; b.title = 'Switch light/dark';
    function paint() { b.textContent = current() === 'dark' ? '☀' : '☾'; }
    b.onclick = function () { var n = current() === 'dark' ? 'light' : 'dark'; apply(n); try { localStorage.setItem(K, n); } catch (e) {} paint(); dispatchEvent(new Event('themechange')); };
    paint(); document.body.appendChild(b);
  });
})();
