document.addEventListener("DOMContentLoaded", function () {
  // 提示条自动消失
  document.querySelectorAll(".alert[data-auto]").forEach(function (el) {
    setTimeout(function () {
      el.style.transition = "opacity .4s";
      el.style.opacity = "0";
      setTimeout(function () { el.remove(); }, 420);
    }, 4200);
  });

  // 需要二次确认的操作
  document.querySelectorAll("[data-confirm]").forEach(function (el) {
    el.addEventListener("click", function (e) {
      if (!window.confirm(el.getAttribute("data-confirm"))) {
        e.preventDefault();
        e.stopPropagation();
      }
    });
  });

  // 表单提交防重复
  document.querySelectorAll("form[data-once]").forEach(function (form) {
    form.addEventListener("submit", function () {
      var btn = form.querySelector("button[type=submit]");
      if (btn) {
        btn.disabled = true;
        btn.dataset.original = btn.innerHTML;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>处理中';
      }
    });
  });

  // 图片预览（选择文件后）
  document.querySelectorAll("input[type=file][data-preview]").forEach(function (input) {
    input.addEventListener("change", function () {
      var box = document.querySelector(input.getAttribute("data-preview"));
      if (!box) return;
      box.innerHTML = "";
      Array.prototype.slice.call(input.files).forEach(function (f) {
        var url = URL.createObjectURL(f);
        var img = document.createElement("img");
        img.src = url;
        box.appendChild(img);
      });
    });
  });
});

window.cqChart = function (domId, option) {
  var el = document.getElementById(domId);
  if (!el || typeof echarts === "undefined") return null;
  var chart = echarts.init(el);
  var base = {
    color: ["#2563eb", "#10b981", "#f59e0b", "#6366f1", "#ef4444", "#0ea5e9"],
    grid: { left: 12, right: 16, top: 34, bottom: 8, containLabel: true },
    tooltip: { trigger: "axis" },
    textStyle: { fontFamily: "PingFang SC, Microsoft YaHei, sans-serif", fontSize: 12 }
  };
  chart.setOption(Object.assign({}, base, option));
  window.addEventListener("resize", function () { chart.resize(); });
  return chart;
};
