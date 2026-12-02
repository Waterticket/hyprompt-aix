'use strict';
(() => {
  const script = document.querySelector('script[data-service-worker]');
  if ('serviceWorker' in navigator && window.isSecureContext && script) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register(script.dataset.serviceWorker, { updateViaCache: 'none' })
        .catch(error => console.warn('킥로그 오프라인 기능을 준비하지 못했습니다.', error));
    });
  }

  const status = document.getElementById('connection-status');
  const updateConnection = () => { if (status) status.hidden = navigator.onLine; };
  window.addEventListener('online', updateConnection);
  window.addEventListener('offline', updateConnection);
  window.addEventListener('pageshow', updateConnection);
  updateConnection();

  const button = document.getElementById('install-app');
  const iosHelp = document.getElementById('ios-install-help');
  const standalone = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  if (iosHelp) iosHelp.hidden = !window.isSecureContext || !isIOS || standalone();

  let installPrompt;
  window.addEventListener('beforeinstallprompt', event => {
    if (!button || standalone()) return;
    event.preventDefault();
    installPrompt = event;
    button.hidden = false;
  });
  button?.addEventListener('click', async () => {
    if (!installPrompt) return;
    const prompt = installPrompt;
    installPrompt = null;
    button.hidden = true;
    try {
      await prompt.prompt();
      await prompt.userChoice;
    } catch (error) {
      console.warn('킥로그 설치 창을 열지 못했습니다.', error);
    }
  });
  window.addEventListener('appinstalled', () => {
    installPrompt = null;
    if (button) button.hidden = true;
    if (iosHelp) iosHelp.hidden = true;
  });
})();
