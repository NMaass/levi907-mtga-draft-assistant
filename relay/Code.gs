// Deploy from the receiving Google account. Only fixed-format public links are sent.
function doPost(e) {
  const repo = 'NMaass/levi907-mtga-draft-assistant';
  const out = s => ContentService.createTextOutput(s);
  const match = /^https:\/\/github\.com\/NMaass\/levi907-mtga-draft-assistant\/issues\/([1-9]\d{0,11})(?:#issuecomment-([1-9]\d{0,15}))?$/.exec(e.postData.contents);
  if (!match) return out('invalid');
  const [url, number, comment] = match;
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const store = PropertiesService.getScriptProperties();
    if (store.getProperty(url)) return out('ok');
    const api = 'https://api.github.com/repos/' + repo + '/issues/';
    const get = path => JSON.parse(UrlFetchApp.fetch(api + path,{followRedirects:false}).getContentText());
    const issue = get(number);
    if (issue.pull_request || issue.html_url !== url.split('#')[0]) return out('invalid');
    const item = comment ? get('comments/' + comment) : issue;
    const cutoff = Date.now() - 86400000;
    if (item.html_url !== url || !(Date.parse(item.created_at) > cutoff)) return out('invalid');
    const title = '[' + repo + '] New ' + (comment ? 'issue comment' : 'issue') + ' #' + number;
    MailApp.sendEmail(Session.getEffectiveUser().getEmail(), title, 'Please review this feedback.\n' + url);
    store.setProperty(url,String(Date.now()));
    for (const [key, time] of Object.entries(store.getProperties())) {
      if (key.startsWith('https://github.com/') && Number(time) < cutoff) store.deleteProperty(key);
    }
    return out('ok');
  } finally {
    lock.releaseLock();
  }
}
