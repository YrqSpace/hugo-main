(function () {
  var KEY = 'tinkerlog-view';

  var p = new URLSearchParams(location.search).get('view');
  if (p === '1') {
    try { localStorage.setItem(KEY, '1'); } catch (e) {}
    var old = document.getElementById('maint-preview');
    if (old) old.remove();
    return;
  }

  var isMe = false;
  try { isMe = localStorage.getItem(KEY) === '1'; } catch (e) {}
  if (isMe) return;

  document.documentElement.style.visibility = 'hidden';

  function show() {
    if (document.getElementById('maint-preview')) return;

    var wrap = document.createElement('div');
    wrap.id = 'maint-preview';
    wrap.style.cssText = 'position:fixed;inset:0;z-index:99999;background:rgba(12,15,20,.9);backdrop-filter:blur(8px);display:flex;align-items:center;justify-content:center;';

    var card = document.createElement('div');
    card.style.cssText = 'width:calc(100% - 40px);max-width:400px;padding:44px 30px 38px;text-align:center;border-radius:16px;background:#fff;color:#222;box-shadow:0 24px 80px rgba(0,0,0,.5);';

    card.innerHTML =
      '<div style="width:46px;height:46px;margin:0 auto 24px;border:3px solid #e5e7eb;border-top-color:#27ae60;border-radius:50%;animation:maint-spin 1s linear infinite"></div>' +
      '<style>@keyframes maint-spin{to{transform:rotate(360deg)}}</style>' +
      '<div style="font-size:22px;font-weight:700;margin-bottom:12px">网站维护中</div>' +
      '<div style="font-size:15px;line-height:1.8;color:#666">请稍候，我们正在进行升级维护，<br>预计将在 24 小时内完成。</div>' +
      '<div style="margin-top:20px;font-size:12px;color:#aaa">tinkerlog · 马上回来</div>';

    wrap.appendChild(card);
    document.body.appendChild(wrap);
    document.documentElement.style.visibility = 'visible';
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', show);
  } else {
    show();
  }
})();
