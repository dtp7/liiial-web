/* Silensial Intro: mejoras progresivas. La app funciona sin JavaScript;
   estas funciones solo agregan persistencia local y conteos. */
(function () {
  "use strict";

  var PRACTICE_PREFIX = "silensial-intro-practice:v1:";

  function safeParseList(raw) {
    if (!raw) return [];
    try {
      var value = JSON.parse(raw);
      return Array.isArray(value) ? value.map(String) : [];
    } catch (error) {
      return [];
    }
  }

  function clearPracticeStorage() {
    try {
      var keys = [];
      for (var index = 0; index < window.localStorage.length; index += 1) {
        var key = window.localStorage.key(index);
        if (key && key.indexOf(PRACTICE_PREFIX) === 0) keys.push(key);
      }
      keys.forEach(function (key) {
        window.localStorage.removeItem(key);
      });
    } catch (error) {
      /* El navegador puede bloquear localStorage; no es un fallo crítico. */
    }
  }

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var message = form.getAttribute("data-confirm") || "¿Continuar?";
      if (!window.confirm(message)) {
        event.preventDefault();
        return;
      }
      if (form.hasAttribute("data-reset-progress")) {
        clearPracticeStorage();
      }
    });
  });

  document.querySelectorAll("[data-practice]").forEach(function (panel) {
    var key = PRACTICE_PREFIX + panel.getAttribute("data-practice");
    var boxes = Array.prototype.slice.call(
      panel.querySelectorAll("[data-practice-item]")
    );
    var status = panel.querySelector("[data-practice-status]");
    var saved = [];

    try {
      saved = safeParseList(window.localStorage.getItem(key));
    } catch (error) {
      saved = [];
    }

    boxes.forEach(function (box) {
      var item = String(box.getAttribute("data-practice-item"));
      box.checked = saved.indexOf(item) !== -1;
      box.addEventListener("change", function () {
        var checked = boxes
          .filter(function (candidate) {
            return candidate.checked;
          })
          .map(function (candidate) {
            return String(candidate.getAttribute("data-practice-item"));
          });
        if (status) {
          status.textContent = checked.length + " de " + boxes.length;
        }
        try {
          window.localStorage.setItem(key, JSON.stringify(checked));
        } catch (error) {
          /* Sin almacenamiento local, la lista sigue funcionando en la página. */
        }
      });
    });

    if (status) {
      var initial = boxes.filter(function (box) {
        return box.checked;
      }).length;
      status.textContent = initial + " de " + boxes.length;
    }
  });

  document.querySelectorAll("[data-quiz-form]").forEach(function (form) {
    var output = form.querySelector("[data-quiz-progress]");
    if (!output) return;

    var radios = Array.prototype.slice.call(
      form.querySelectorAll('input[type="radio"]')
    );
    var update = function () {
      var answered = new Set();
      radios.forEach(function (radio) {
        if (radio.checked) answered.add(radio.name);
      });
      output.textContent = String(answered.size);
    };

    radios.forEach(function (radio) {
      radio.addEventListener("change", update);
    });
    update();
  });

  document.querySelectorAll("[data-print]").forEach(function (button) {
    button.addEventListener("click", function () {
      window.print();
    });
  });
})();
