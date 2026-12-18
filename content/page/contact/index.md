---
title: "联系我"
description: "邮件反馈——想说什么直接写"
comments: false
---

<div class="cf-card">
  <div class="cf-hd"><i></i><h3>邮件反馈</h3><span>Direct line</span></div>
  <p class="cf-tip">吐槽、提问、求教程、报 bug、想唠两句都行——表单直通我的收件箱，看到就回。嫌表单麻烦也可以直接写信：<a href="mailto:help@tkbox.eu.cc">help@tkbox.eu.cc</a></p>
  <form id="cf-form" novalidate>
    <label class="cf-field">
      <span>称呼 *</span>
      <input type="text" name="name" maxlength="100" placeholder="怎么称呼你">
    </label>
    <label class="cf-field">
      <span>邮箱（选填，方便我回复你）</span>
      <input type="email" name="email" maxlength="200" placeholder="example@mail.com">
    </label>
    <label class="cf-field">
      <span>想说的话 *</span>
      <textarea name="message" maxlength="5000" rows="7" placeholder="随便写，上限 5000 字"></textarea>
    </label>
    <input class="cf-hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <button class="cf-send" type="submit">发 送</button>
    <p class="cf-status" id="cf-status" role="status"></p>
  </form>
</div>

<script>
(function () {
  // ★ 部署 Worker 后，把地址填到这里，例如：
  //   https://tink-mail.你的子域.workers.dev
  var WORKER_URL = "https://email.tink.kz.ci";

  var form = document.getElementById("cf-form");
  if (!form) return;
  var status = document.getElementById("cf-status");
  var btn = form.querySelector(".cf-send");

  function say(text, ok) {
    status.textContent = text;
    status.className = "cf-status" + (ok === undefined ? "" : ok ? " ok" : " err");
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!WORKER_URL) {
      say("反馈通道还没接上：先部署 Worker 并在页面里填上地址", false);
      return;
    }

    var d = {
      name: form.elements.name.value.trim(),
      email: form.elements.email.value.trim(),
      message: form.elements.message.value.trim(),
      website: form.elements.website.value,
    };
    if (!d.name || !d.message) {
      say("称呼和内容要填上", false);
      return;
    }
    if (d.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) {
      say("邮箱格式不太对", false);
      return;
    }

    btn.disabled = true;
    btn.textContent = "发送中…";
    fetch(WORKER_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(d),
    })
      .then(function (r) {
        return r.json();
      })
      .then(function (j) {
        if (j.ok) {
          form.reset();
          say("已送达，我看到就回你 ✔", true);
        } else {
          say(j.error || "发送失败，稍后再试试", false);
        }
      })
      .catch(function () {
        say("网络开小差了，稍后再试", false);
      })
      .finally(function () {
        btn.disabled = false;
        btn.textContent = "发 送";
      });
  });
})();
</script>
