'use strict';
const HOST = 'https://qgrab-lrin.onrender.com';
document.addEventListener('DOMContentLoaded', function () {
  var grab = document.getElementById('grabTabBtn');
  var open = document.getElementById('openSiteBtn');
  if (grab) grab.addEventListener('click', function () {
    if (typeof chrome !== 'undefined' && chrome.tabs && chrome.tabs.query) {
      chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
        var url = tabs[0] ? encodeURIComponent(tabs[0].url) : '';
        chrome.tabs.create({ url: HOST + '/?url=' + url });
      });
    } else { window.open(HOST, '_blank', 'noopener'); }
  });
  if (open) open.addEventListener('click', function () {
    if (typeof chrome !== 'undefined' && chrome.tabs && chrome.tabs.create) chrome.tabs.create({ url: HOST });
    else window.open(HOST, '_blank', 'noopener');
  });
});
