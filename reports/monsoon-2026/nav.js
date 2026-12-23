/* PharmEasy top-nav dropdowns + hamburger, copied from the Fever Watch city page (assets/js/desktop.js wireNav). */
(function () {
  function wireNav() {
    var burger = document.querySelector(".pe-burger");
    var topnav = document.getElementById("pe-topnav");
    function closeDrops() {
      Array.prototype.forEach.call(document.querySelectorAll(".pe-nav-item.open"), function (o) {
        o.classList.remove("open");
        var b = o.querySelector(".pe-nav-btn"); if (b) b.setAttribute("aria-expanded", "false");
      });
    }
    function closePanel() { if (topnav) topnav.classList.remove("open"); if (burger) { burger.setAttribute("aria-expanded", "false"); burger.innerHTML = "&#9776;"; } }
    if (burger && topnav) {
      burger.addEventListener("click", function (e) {
        e.stopPropagation();
        var open = topnav.classList.toggle("open");
        burger.setAttribute("aria-expanded", open ? "true" : "false");
        burger.innerHTML = open ? "&#10005;" : "&#9776;";
        if (!open) closeDrops();
      });
    }
    Array.prototype.forEach.call(document.querySelectorAll(".pe-nav-btn"), function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        var item = btn.parentNode, willOpen = !item.classList.contains("open");
        closeDrops();
        if (willOpen) { item.classList.add("open"); btn.setAttribute("aria-expanded", "true"); }
      });
    });
    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!(t.closest && (t.closest(".pe-topnav") || t.closest(".pe-burger")))) { closeDrops(); closePanel(); }
    });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" || e.keyCode === 27) { closeDrops(); closePanel(); } });
  }
  wireNav();
})();
