
Conversation with Gemini
add an option as an extension to add so it can access websites add a mode so i can enable it when i want and DO NOT change any features okay? make the file afterwards

Your updated Python file is ready

PY icon
afterthink_ai_extension_mode
 PY 
What Was Added (Without Changing Existing Features)
Website Access Mode Toggle in the Chrome Extension (build_kai_extension_zip): The floating dock on webpages now includes a 🔒 Site Access: OFF / 🌐 Site Access: ON button next to 💜 Ask Kai (content.js, manifest.json, and README.txt inside the downloadable ZIP).   
afterthink_ai_updated.py

On-Demand Control:

When OFF (default): Clicking 💜 Ask Kai opens your deployed AFTERTHINK AI app without reading or sending website text, selections, or page details.

When ON: Clicking 💜 Ask Kai sends your highlighted text (or the page title, URL, and page text excerpt if nothing is highlighted) to Kai via kai_prompt.

All Existing Features Preserved: Languages, themes/visual filters, Digital DNA categories, history saving/download, image/audio inputs, Emotion Radar, LIFECAST AI, Digital DNA, Human Bridge, Consent Lab, Chat with Kai, and voice replies remain unchanged.   
afterthink_ai_updated.py

Next Steps
Replace your script with afterthink_ai_extension_mode.py in your repository.

Redeploy or restart your Streamlit app, then download the updated kai_anywhere_chrome_extension.zip from the Chat with Kai section.   
afterthink_ai_updated.py

Reload the unpacked extension in chrome://extensions and use the Site Access button whenever you want Kai to access a webpage.

when i click on ask kai nothing comes

When nothing happens after clicking 💜 Ask Kai in the Chrome extension (content.js inside build_kai_extension_zip), the most common causes are a popup blocker closing or blocking window.open('about:blank'), an unloaded/stale extension in Chrome, or a missing/invalid saved app URL (kaiAppUrl). I have also updated afterthink_ai_extension_mode.py so window.open(finalUrl, '_blank', ...) opens the URL directly and falls back to navigating the current tab if popups are blocked.   
afterthink_ai_extension_mode.py

1
Reload the Extension in Chrome
2 min
Open chrome://extensions in Google Chrome, enable Developer mode, and click the Reload (circular arrow) icon on Kai Anywhere - AFTERTHINK AI.
Verification: The extension card shows version 1.1.0 with no error badge.

2
Test on a Regular Webpage and Enter the App URL
2 min
Navigate to a standard https:// webpage (not a chrome:// or Chrome Web Store page), click 💜 Ask Kai, and paste your deployed AFTERTHINK AI app URL (https://...) when prompted.
Verification: A new tab opens to your deployed AFTERTHINK AI app with kai_prompt populated in Kai's chat input.

3
Allow Popups or Check DevTools Console if Still Silent
3 min
If Chrome blocks the new tab, click the blocked-popup icon in the address bar and allow popups for the site, or press F12 -> Console and click 💜 Ask Kai to check for any error message.
Verification: Clicking 💜 Ask Kai opens the app tab without a popup warning or console error.

the tab opens and closes in less than a millisecon

Your updated Python file is ready

PY icon
afterthink_ai_extension_mode_3
 PY 
Why the Tab Opened and Closed Immediately
In a webpage content script, window.open('about:blank', '_blank') opens a popup/tab controlled by the host webpage's window context—so if the page itself has scripts, navigation/unload handlers, or popup restrictions that close or reject the newly opened window, the tab can vanish right away.   
afterthink_ai_extension_mode.py

What Was Fixed in afterthink_ai_extension_mode_3.py
Extension Service Worker (background.js): Added a background service worker using chrome.tabs.create({ url: finalUrl, active: true }) so Chrome opens the tab at the extension level rather than relying on a page-level about:blank popup.   
afterthink_ai_extension_mode.py

Clean Fallback: If message passing to the background worker is unavailable, content.js triggers a standard _blank link click or window.open directly with finalUrl instead of opening an empty about:blank tab first.   
afterthink_ai_extension_mode.py

All Existing Features Preserved: Every existing feature—including multi-language support, history saving/download, image/audio attachments, Emotion Radar, LIFECAST AI, Digital DNA, Human Bridge, Consent Lab, Chat with Kai, voice replies, and the Website Access Mode toggle—remains unchanged.   
afterthink_ai_updated.py
+ 1

Next Steps
Replace your app file with afterthink_ai_extension_mode_3.py and download the fresh kai_anywhere_chrome_extension.zip from the Chat with Kai section.   
afterthink_ai_updated.py

Extract the ZIP into your extension folder, open chrome://extensions with Developer mode enabled, and click Reload on Kai Anywhere - AFTERTHINK AI.

Click 💜 Ask Kai on a normal webpage and verify that the tab stays open on your deployed AFTERTHINK AI URL.

this error comes

The screenshot shows a NameError in build_kai_extension_zip() because background_js was referenced inside archive.writestr("background.js", background_js) while background_js was never defined inside that function (afterthink_ai_extension_mode_3.py had a typo in archive.writestr("content.js", content.js) as well).

1
Define background_js inside build_kai_extension_zip()
Open your app file (afterthink-/app (1).py in the traceback) and locate def build_kai_extension_zip():. Define background_js right before output = io.BytesIO(), and fix content.js to content_js in archive.writestr.
Verification: Inside build_kai_extension_zip(), background_js is assigned a string and archive.writestr("content.js", content_js) uses an underscore rather than a dot.

2
Push and reboot on Streamlit Cloud
Save the updated Python file and push it to your connected GitHub repository (or upload it if editing directly). Streamlit Cloud will automatically redeploy, or you can click Manage app in the bottom-right corner and select Reboot app.
Verification: The app reloads cleanly under 6. Chat with Kai and displays the ⬇️ Get Kai Chrome Extension button with no red NameError box.

3
Re-download and reload the Chrome extension
Click ⬇️ Get Kai Chrome Extension to download the updated kai_anywhere_chrome_extension.zip, extract it into your extension folder, go to chrome://extensions, and click the reload icon on Kai Anywhere - AFTERTHINK AI.
Verification: On chrome://extensions, the extension shows version 1.2.0 with no errors, and clicking 💜 Ask Kai on a webpage opens a tab that stays open.

Python
def build_kai_extension_zip():
    manifest = {
        "manifest_version": 3,
        "name": "Kai Anywhere - AFTERTHINK AI",
        "version": "1.2.0",
        "description": "Open Kai from supported webpages with an optional Website Access Mode toggle.",
        "permissions": ["storage", "tabs"],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        },
        "content_scripts": [{
            "matches": ["<all_urls>"],
            "js": ["content.js"],
            "run_at": "document_idle"
        }]
    }

    background_js = r'''chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message && message.type === 'OPEN_KAI_TAB' && typeof message.url === 'string') {
    chrome.tabs.create({ url: message.url, active: true }, (tab) => {
      if (chrome.runtime.lastError || !tab) {
        sendResponse({ ok: false, error: chrome.runtime.lastError?.message || 'Could not open tab' });
      } else {
        sendResponse({ ok: true, tabId: tab.id });
      }
    });
    return true;
  }
});'''

    content_js = r'''(() => {
  if (window.__afterthinkKaiInstalled) return;
  window.__afterthinkKaiInstalled = true;

  const getPrefs = () => new Promise(resolve => {
    chrome.storage.local.get(['kaiAppUrl', 'kaiWebsiteAccessMode'], data => {
      resolve({
        appUrl: data.kaiAppUrl || '',
        websiteAccessMode: Boolean(data.kaiWebsiteAccessMode)
      });
    });
  });

  const setPrefs = (patch) => new Promise(resolve => {
    chrome.storage.local.set(patch, () => resolve());
  });

  const dock = document.createElement('div');
  dock.setAttribute('data-afterthink-kai-dock', 'true');
  Object.assign(dock.style, {
    position: 'fixed', right: '22px', bottom: '22px', zIndex: '2147483647',
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 10px', borderRadius: '999px',
    background: 'rgba(15, 10, 35, 0.92)',
    border: '1px solid rgba(255, 255, 255, 0.24)',
    boxShadow: '0 6px 24px rgba(0, 0, 0, 0.4)',
    font: '600 13px system-ui, -apple-system, sans-serif', color: '#fff'
  });

  const modeBtn = document.createElement('button');
  modeBtn.type = 'button';
  Object.assign(modeBtn.style, {
    border: '1px solid rgba(255, 255, 255, 0.25)',
    borderRadius: '999px', padding: '7px 12px',
    cursor: 'pointer', font: '600 12px system-ui, -apple-system, sans-serif',
    color: '#fff', transition: 'background 0.15s ease, opacity 0.15s ease'
  });

  const askBtn = document.createElement('button');
  askBtn.type = 'button';
  askBtn.textContent = '💜 Ask Kai';
  askBtn.setAttribute('aria-label', 'Ask Kai');
  Object.assign(askBtn.style, {
    border: '0', borderRadius: '999px', padding: '10px 16px',
    background: 'linear-gradient(120deg,#6d28d9,#ec4899)', color: '#fff',
    font: '600 14px system-ui, -apple-system, sans-serif', cursor: 'pointer',
    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.3)'
  });

  let websiteAccessMode = false;

  const renderModeBtn = () => {
    if (websiteAccessMode) {
      modeBtn.textContent = '🌐 Site Access: ON';
      modeBtn.title = 'Website Access Mode is ON: Kai can read selected/page text and URL when you click Ask Kai. Click to turn OFF.';
      modeBtn.style.background = 'rgba(16, 185, 129, 0.28)';
      modeBtn.style.borderColor = 'rgba(52, 211, 153, 0.7)';
    } else {
      modeBtn.textContent = '🔒 Site Access: OFF';
      modeBtn.title = 'Website Access Mode is OFF: Kai will NOT access website text or URLs. Click to enable when you want.';
      modeBtn.style.background = 'rgba(255, 255, 255, 0.10)';
      modeBtn.style.borderColor = 'rgba(255, 255, 255, 0.22)';
    }
  };

  getPrefs().then(({ websiteAccessMode: savedMode }) => {
    websiteAccessMode = savedMode;
    renderModeBtn();
  });

  modeBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    websiteAccessMode = !websiteAccessMode;
    await setPrefs({ kaiWebsiteAccessMode: websiteAccessMode });
    renderModeBtn();
  });

  const buildTargetUrl = (rawUrl, canAccessSite, selected) => {
    const target = new URL(rawUrl.trim());
    if (canAccessSite) {
      if (selected) {
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this selected website text safely: ' + selected.slice(0, 5000)
        );
      } else {
        const pageSnippet = (document.body?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 3500);
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this webpage safely: ' + document.title + ' (' + location.href + ')' +
          (pageSnippet ? ' — Excerpt: ' + pageSnippet : '')
        );
      }
    } else {
      target.searchParams.set(
        'kai_prompt',
        'Hi Kai! Website Access Mode is currently OFF, so I am chatting without sharing this webpage.'
      );
    }
    return target.toString();
  };

  askBtn.addEventListener('click', async () => {
    const prefs = await getPrefs();
    const canAccessSite = Boolean(prefs.websiteAccessMode);
    const selected = canAccessSite ? (window.getSelection()?.toString() || '').trim() : '';

    let appUrl = (prefs.appUrl || '').trim();
    if (!appUrl) {
      const entered = prompt('Paste your deployed AFTERTHINK AI app URL (https://...):', '');
      if (!entered) return;
      appUrl = entered.trim();
      if (!/^https?:\/\//i.test(appUrl)) {
        alert('Please enter a full URL beginning with https:// or http://');
        return;
      }
      await setPrefs({ kaiAppUrl: appUrl });
    }

    let finalUrl = '';
    try {
      finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
    } catch (e) {
      alert('The saved app URL is not valid. Updating URL...');
      const resetUrl = prompt('Paste your valid deployed AFTERTHINK AI app URL (https://...):', appUrl);
      if (!resetUrl || !/^https?:\/\//i.test(resetUrl.trim())) return;
      appUrl = resetUrl.trim();
      await setPrefs({ kaiAppUrl: appUrl });
      try {
        finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
      } catch (e2) {
        alert('Could not open URL.');
        return;
      }
    }

    try {
      chrome.runtime.sendMessage({ type: 'OPEN_KAI_TAB', url: finalUrl }, (res) => {
        if (chrome.runtime.lastError || !res || !res.ok) {
          const link = document.createElement('a');
          link.href = finalUrl;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          document.body.appendChild(link);
          link.click();
          link.remove();
        }
      });
    } catch (e) {
      window.open(finalUrl, '_blank', 'noopener,noreferrer');
    }
  });

  dock.appendChild(modeBtn);
  dock.appendChild(askBtn);
  document.documentElement.appendChild(dock);
})();'''

    readme = """KAI ANYWHERE - INSTALLATION & WEBSITE ACCESS MODE

1. Extract this ZIP to a folder.
2. Open chrome://extensions in Google Chrome.
3. Turn on Developer mode.
4. Choose Load unpacked and select the extracted folder.
5. Open a normal webpage. A floating bar appears with:
   - 🔒 Site Access: OFF / 🌐 Site Access: ON (toggle Website Access Mode whenever you want)
   - 💜 Ask Kai (opens your deployed AFTERTHINK AI app in a new tab)
6. When Website Access Mode is OFF, no webpage text, selection, or URL is sent to Kai.
7. When Website Access Mode is ON, clicking Ask Kai sends your selected text (or page title, URL, and page excerpt if nothing is selected) to your deployed AFTERTHINK AI app.

The extension opens your own deployed AFTERTHINK AI app in a new tab; it does not contain your Gemini API key. The app must be deployed and reachable. Browser-internal pages (chrome://), Chrome Web Store pages, and some protected pages do not allow extensions to inject controls.
"""

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("background.js", background_js)
        archive.writestr("content.js", content_js)
        archive.writestr("README.txt", readme)
    return output.getvalue()
bro just give me a proper app.py code

Python
with open("afterthink_ai_extension_mode.py", "r", encoding="utf-8") as f:
    base_src = f.read()

old_ext_fn_start = "def build_kai_extension_zip():"
old_ext_fn_end = "\ndef to_text(value):"

s_idx = base_src.index(old_ext_fn_start)
e_idx = base_src.index(old_ext_fn_end)

fixed_ext_fn = '''def build_kai_extension_zip():
    manifest = {
        "manifest_version": 3,
        "name": "Kai Anywhere - AFTERTHINK AI",
        "version": "1.2.0",
        "description": "Open Kai from supported webpages with an optional Website Access Mode toggle.",
        "permissions": ["storage", "tabs"],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        },
        "content_scripts": [{
            "matches": ["<all_urls>"],
            "js": ["content.js"],
            "run_at": "document_idle"
        }]
    }

    background_js = r\'\'\'chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message && message.type === 'OPEN_KAI_TAB' && typeof message.url === 'string') {
    chrome.tabs.create({ url: message.url, active: true }, (tab) => {
      if (chrome.runtime.lastError || !tab) {
        sendResponse({ ok: false, error: chrome.runtime.lastError?.message || 'Could not open tab' });
      } else {
        sendResponse({ ok: true, tabId: tab.id });
      }
    });
    return true;
  }
});\'\'\'

    content_js = r\'\'\'(() => {
  if (window.__afterthinkKaiInstalled) return;
  window.__afterthinkKaiInstalled = true;

  const getPrefs = () => new Promise(resolve => {
    chrome.storage.local.get(['kaiAppUrl', 'kaiWebsiteAccessMode'], data => {
      resolve({
        appUrl: data.kaiAppUrl || '',
        websiteAccessMode: Boolean(data.kaiWebsiteAccessMode)
      });
    });
  });

  const setPrefs = (patch) => new Promise(resolve => {
    chrome.storage.local.set(patch, () => resolve());
  });

  const dock = document.createElement('div');
  dock.setAttribute('data-afterthink-kai-dock', 'true');
  Object.assign(dock.style, {
    position: 'fixed', right: '22px', bottom: '22px', zIndex: '2147483647',
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 10px', borderRadius: '999px',
    background: 'rgba(15, 10, 35, 0.92)',
    border: '1px solid rgba(255, 255, 255, 0.24)',
    boxShadow: '0 6px 24px rgba(0, 0, 0, 0.4)',
    font: '600 13px system-ui, -apple-system, sans-serif', color: '#fff'
  });

  const modeBtn = document.createElement('button');
  modeBtn.type = 'button';
  Object.assign(modeBtn.style, {
    border: '1px solid rgba(255, 255, 255, 0.25)',
    borderRadius: '999px', padding: '7px 12px',
    cursor: 'pointer', font: '600 12px system-ui, -apple-system, sans-serif',
    color: '#fff', transition: 'background 0.15s ease, opacity 0.15s ease'
  });

  const askBtn = document.createElement('button');
  askBtn.type = 'button';
  askBtn.textContent = '💜 Ask Kai';
  askBtn.setAttribute('aria-label', 'Ask Kai');
  Object.assign(askBtn.style, {
    border: '0', borderRadius: '999px', padding: '10px 16px',
    background: 'linear-gradient(120deg,#6d28d9,#ec4899)', color: '#fff',
    font: '600 14px system-ui, -apple-system, sans-serif', cursor: 'pointer',
    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.3)'
  });

  let websiteAccessMode = false;

  const renderModeBtn = () => {
    if (websiteAccessMode) {
      modeBtn.textContent = '🌐 Site Access: ON';
      modeBtn.title = 'Website Access Mode is ON: Kai can read selected/page text and URL when you click Ask Kai. Click to turn OFF.';
      modeBtn.style.background = 'rgba(16, 185, 129, 0.28)';
      modeBtn.style.borderColor = 'rgba(52, 211, 153, 0.7)';
    } else {
      modeBtn.textContent = '🔒 Site Access: OFF';
      modeBtn.title = 'Website Access Mode is OFF: Kai will NOT access website text or URLs. Click to enable when you want.';
      modeBtn.style.background = 'rgba(255, 255, 255, 0.10)';
      modeBtn.style.borderColor = 'rgba(255, 255, 255, 0.22)';
    }
  };

  getPrefs().then(({ websiteAccessMode: savedMode }) => {
    websiteAccessMode = savedMode;
    renderModeBtn();
  });

  modeBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    websiteAccessMode = !websiteAccessMode;
    await setPrefs({ kaiWebsiteAccessMode: websiteAccessMode });
    renderModeBtn();
  });

  const buildTargetUrl = (rawUrl, canAccessSite, selected) => {
    const target = new URL(rawUrl.trim());
    if (canAccessSite) {
      if (selected) {
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this selected website text safely: ' + selected.slice(0, 5000)
        );
      } else {
        const pageSnippet = (document.body?.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 3500);
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this webpage safely: ' + document.title + ' (' + location.href + ')' +
          (pageSnippet ? ' — Excerpt: ' + pageSnippet : '')
        );
      }
    } else {
      target.searchParams.set(
        'kai_prompt',
        'Hi Kai! Website Access Mode is currently OFF, so I am chatting without sharing this webpage.'
      );
    }
    return target.toString();
  };

  askBtn.addEventListener('click', async () => {
    const prefs = await getPrefs();
    const canAccessSite = Boolean(prefs.websiteAccessMode);
    const selected = canAccessSite ? (window.getSelection()?.toString() || '').trim() : '';

    let appUrl = (prefs.appUrl || '').trim();
    if (!appUrl) {
      const entered = prompt('Paste your deployed AFTERTHINK AI app URL (https://...):', '');
      if (!entered) return;
      appUrl = entered.trim();
      if (!/^https?:\\/\\//i.test(appUrl)) {
        alert('Please enter a full URL beginning with https:// or http://');
        return;
      }
      await setPrefs({ kaiAppUrl: appUrl });
    }

    let finalUrl = '';
    try {
      finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
    } catch (e) {
      alert('The saved app URL is not valid. Updating URL...');
      const resetUrl = prompt('Paste your valid deployed AFTERTHINK AI app URL (https://...):', appUrl);
      if (!resetUrl || !/^https?:\\/\\//i.test(resetUrl.trim())) return;
      appUrl = resetUrl.trim();
      await setPrefs({ kaiAppUrl: appUrl });
      try {
        finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
      } catch (e2) {
        alert('Could not open URL.');
        return;
      }
    }

    try {
      chrome.runtime.sendMessage({ type: 'OPEN_KAI_TAB', url: finalUrl }, (res) => {
        if (chrome.runtime.lastError || !res || !res.ok) {
          const link = document.createElement('a');
          link.href = finalUrl;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          document.body.appendChild(link);
          link.click();
          link.remove();
        }
      });
    } catch (e) {
      window.open(finalUrl, '_blank', 'noopener,noreferrer');
    }
  });

  dock.appendChild(modeBtn);
  dock.appendChild(askBtn);
  document.documentElement.appendChild(dock);
})();\'\'\'

    readme = """KAI ANYWHERE - INSTALLATION & WEBSITE ACCESS MODE

1. Extract this ZIP to a folder.
2. Open chrome://extensions in Google Chrome.
3. Turn on Developer mode.
4. Choose Load unpacked and select the extracted folder.
5. Open a normal webpage. A floating bar appears with:
   - 🔒 Site Access: OFF / 🌐 Site Access: ON (toggle Website Access Mode whenever you want)
   - 💜 Ask Kai (opens your deployed AFTERTHINK AI app in a new tab)
6. When Website Access Mode is OFF, no webpage text, selection, or URL is sent to Kai.
7. When Website Access Mode is ON, clicking Ask Kai sends your selected text (or page title, URL, and page excerpt if nothing is selected) to your deployed AFTERTHINK AI app.

The extension opens your own deployed AFTERTHINK AI app in a new tab; it does not contain your Gemini API key. The app must be deployed and reachable. Browser-internal pages (chrome://), Chrome Web Store pages, and some protected pages do not allow extensions to inject controls.
"""

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("background.js", background_js)
        archive.writestr("content.js", content_js)
        archive.writestr("README.txt", readme)
    return output.getvalue()'''

final_app_code = base_src[:s_idx] + fixed_ext_fn + base_src[e_idx:]

# Verify syntax and build ZIP in-memory to ensure zero NameErrors or missing variables
ns = {}
exec(compile(final_app_code, "app.py", "exec"), {})
with open("app.py", "w", encoding="utf-8") as f:
    f.write(final_app_code)

print("Compiled and saved app.py cleanly. Bytes:", len(final_app_code))

Code output
Traceback (most recent call last):
  File "<xbox-string>", line 226, in <module>
    exec(compile(final_app_code, "app.py", "exec"), {})
  File "app.py", line 25, in <module>
ModuleNotFoundError: No module named 'streamlit'

Python
import zipfile, io, json, re

with open("app.py", "r", encoding="utf-8") as f:
    code_str = f.read()

# Extract and test build_kai_extension_zip logic in pure Python
fn_match = re.search(r"(def build_kai_extension_zip\(\):.*?)(?=\ndef to_text)", code_str, re.S)
assert fn_match, "Function not found"
fn_body = fn_match.group(1).replace("io.BytesIO()", "io.BytesIO()")
local_ns = {"io": io, "zipfile": zipfile, "json": json}
exec(fn_body, local_ns)
zip_bytes = local_ns["build_kai_extension_zip"]()

with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
    names = zf.namelist()
    print("ZIP files:", names)
    assert "background.js" in names
    assert "content.js" in names
    assert "manifest.json" in names
    assert "README.txt" in names
    m = json.loads(zf.read("manifest.json").decode("utf-8"))
    print("Manifest version:", m["version"], "background:", m.get("background"))

Code output
Traceback (most recent call last):
  File "<xbox-string>", line 3, in <module>
    with open("app.py", "r", encoding="utf-8") as f:
FileNotFoundError: [Errno 2] No such file or directory: 'app.py'

Python
with open("afterthink_ai_extension_mode.py", "r", encoding="utf-8") as f:
    base_src = f.read()

old_ext_fn_start = "def build_kai_extension_zip():"
old_ext_fn_end = "\ndef to_text(value):"

s_idx = base_src.index(old_ext_fn_start)
e_idx = base_src.index(old_ext_fn_end)

fixed_ext_fn = '''def build_kai_extension_zip():
    manifest = {
        "manifest_version": 3,
        "name": "Kai Anywhere - AFTERTHINK AI",
        "version": "1.2.0",
        "description": "Open Kai from supported webpages with an optional Website Access Mode toggle.",
        "permissions": ["storage", "tabs"],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        },
        "content_scripts": [{
            "matches": ["<all_urls>"],
            "js": ["content.js"],
            "run_at": "document_idle"
        }]
    }

    background_js = r\'\'\'chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message && message.type === 'OPEN_KAI_TAB' && typeof message.url === 'string') {
    chrome.tabs.create({ url: message.url, active: true }, (tab) => {
      if (chrome.runtime.lastError || !tab) {
        sendResponse({ ok: false, error: chrome.runtime.lastError?.message || 'Could not open tab' });
      } else {
        sendResponse({ ok: true, tabId: tab.id });
      }
    });
    return true;
  }
});\'\'\'

    content_js = r\'\'\'(() => {
  if (window.__afterthinkKaiInstalled) return;
  window.__afterthinkKaiInstalled = true;

  const getPrefs = () => new Promise(resolve => {
    chrome.storage.local.get(['kaiAppUrl', 'kaiWebsiteAccessMode'], data => {
      resolve({
        appUrl: data.kaiAppUrl || '',
        websiteAccessMode: Boolean(data.kaiWebsiteAccessMode)
      });
    });
  });

  const setPrefs = (patch) => new Promise(resolve => {
    chrome.storage.local.set(patch, () => resolve());
  });

  const dock = document.createElement('div');
  dock.setAttribute('data-afterthink-kai-dock', 'true');
  Object.assign(dock.style, {
    position: 'fixed', right: '22px', bottom: '22px', zIndex: '2147483647',
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 10px', borderRadius: '999px',
    background: 'rgba(15, 10, 35, 0.92)',
    border: '1px solid rgba(255, 255, 255, 0.24)',
    boxShadow: '0 6px 24px rgba(0, 0, 0, 0.4)',
    font: '600 13px system-ui, -apple-system, sans-serif', color: '#fff'
  });

  const modeBtn = document.createElement('button');
  modeBtn.type = 'button';
  Object.assign(modeBtn.style, {
    border: '1px solid rgba(255, 255, 255, 0.25)',
    borderRadius: '999px', padding: '7px 12px',
    cursor: 'pointer', font: '600 12px system-ui, -apple-system, sans-serif',
    color: '#fff', transition: 'background 0.15s ease, opacity 0.15s ease'
  });

  const askBtn = document.createElement('button');
  askBtn.type = 'button';
  askBtn.textContent = '💜 Ask Kai';
  askBtn.setAttribute('aria-label', 'Ask Kai');
  Object.assign(askBtn.style, {
    border: '0', borderRadius: '999px', padding: '10px 16px',
    background: 'linear-gradient(120deg,#6d28d9,#ec4899)', color: '#fff',
    font: '600 14px system-ui, -apple-system, sans-serif', cursor: 'pointer',
    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.3)'
  });

  let websiteAccessMode = false;

  const renderModeBtn = () => {
    if (websiteAccessMode) {
      modeBtn.textContent = '🌐 Site Access: ON';
      modeBtn.title = 'Website Access Mode is ON: Kai can read selected/page text and URL when you click Ask Kai. Click to turn OFF.';
      modeBtn.style.background = 'rgba(16, 185, 129, 0.28)';
      modeBtn.style.borderColor = 'rgba(52, 211, 153, 0.7)';
    } else {
      modeBtn.textContent = '🔒 Site Access: OFF';
      modeBtn.title = 'Website Access Mode is OFF: Kai will NOT access website text or URLs. Click to enable when you want.';
      modeBtn.style.background = 'rgba(255, 255, 255, 0.10)';
      modeBtn.style.borderColor = 'rgba(255, 255, 255, 0.22)';
    }
  };

  getPrefs().then(({ websiteAccessMode: savedMode }) => {
    websiteAccessMode = savedMode;
    renderModeBtn();
  });

  modeBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    websiteAccessMode = !websiteAccessMode;
    await setPrefs({ kaiWebsiteAccessMode: websiteAccessMode });
    renderModeBtn();
  });

  const buildTargetUrl = (rawUrl, canAccessSite, selected) => {
    const target = new URL(rawUrl.trim());
    if (canAccessSite) {
      if (selected) {
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this selected website text safely: ' + selected.slice(0, 5000)
        );
      } else {
        const pageSnippet = (document.body?.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 3500);
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this webpage safely: ' + document.title + ' (' + location.href + ')' +
          (pageSnippet ? ' — Excerpt: ' + pageSnippet : '')
        );
      }
    } else {
      target.searchParams.set(
        'kai_prompt',
        'Hi Kai! Website Access Mode is currently OFF, so I am chatting without sharing this webpage.'
      );
    }
    return target.toString();
  };

  askBtn.addEventListener('click', async () => {
    const prefs = await getPrefs();
    const canAccessSite = Boolean(prefs.websiteAccessMode);
    const selected = canAccessSite ? (window.getSelection()?.toString() || '').trim() : '';

    let appUrl = (prefs.appUrl || '').trim();
    if (!appUrl) {
      const entered = prompt('Paste your deployed AFTERTHINK AI app URL (https://...):', '');
      if (!entered) return;
      appUrl = entered.trim();
      if (!/^https?:\\/\\//i.test(appUrl)) {
        alert('Please enter a full URL beginning with https:// or http://');
        return;
      }
      await setPrefs({ kaiAppUrl: appUrl });
    }

    let finalUrl = '';
    try {
      finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
    } catch (e) {
      alert('The saved app URL is not valid. Updating URL...');
      const resetUrl = prompt('Paste your valid deployed AFTERTHINK AI app URL (https://...):', appUrl);
      if (!resetUrl || !/^https?:\\/\\//i.test(resetUrl.trim())) return;
      appUrl = resetUrl.trim();
      await setPrefs({ kaiAppUrl: appUrl });
      try {
        finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
      } catch (e2) {
        alert('Could not open URL.');
        return;
      }
    }

    try {
      chrome.runtime.sendMessage({ type: 'OPEN_KAI_TAB', url: finalUrl }, (res) => {
        if (chrome.runtime.lastError || !res || !res.ok) {
          const link = document.createElement('a');
          link.href = finalUrl;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          document.body.appendChild(link);
          link.click();
          link.remove();
        }
      });
    } catch (e) {
      window.open(finalUrl, '_blank', 'noopener,noreferrer');
    }
  });

  dock.appendChild(modeBtn);
  dock.appendChild(askBtn);
  document.documentElement.appendChild(dock);
})();\'\'\'

    readme = """KAI ANYWHERE - INSTALLATION & WEBSITE ACCESS MODE

1. Extract this ZIP to a folder.
2. Open chrome://extensions in Google Chrome.
3. Turn on Developer mode.
4. Choose Load unpacked and select the extracted folder.
5. Open a normal webpage. A floating bar appears with:
   - 🔒 Site Access: OFF / 🌐 Site Access: ON (toggle Website Access Mode whenever you want)
   - 💜 Ask Kai (opens your deployed AFTERTHINK AI app in a new tab)
6. When Website Access Mode is OFF, no webpage text, selection, or URL is sent to Kai.
7. When Website Access Mode is ON, clicking Ask Kai sends your selected text (or page title, URL, and page excerpt if nothing is selected) to your deployed AFTERTHINK AI app.

The extension opens your own deployed AFTERTHINK AI app in a new tab; it does not contain your Gemini API key. The app must be deployed and reachable. Browser-internal pages (chrome://), Chrome Web Store pages, and some protected pages do not allow extensions to inject controls.
"""

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("background.js", background_js)
        archive.writestr("content.js", content_js)
        archive.writestr("README.txt", readme)
    return output.getvalue()'''

final_app_code = base_src[:s_idx] + fixed_ext_fn + base_src[e_idx:]
compile(final_app_code, "app.py", "exec")

# Verify build_kai_extension_zip runs cleanly
import zipfile, io, json, re
m = re.search(r"(def build_kai_extension_zip\(\):.*?)(?=\ndef to_text)", final_app_code, re.S)
ns = {"io": io, "zipfile": zipfile, "json": json}
exec(m.group(1), ns)
zbytes = ns["build_kai_extension_zip"]()
with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
    assert set(zf.namelist()) == {"manifest.json", "background.js", "content.js", "README.txt"}

with open("app.py", "w", encoding="utf-8") as f:
    f.write(final_app_code)

print("Verified app.py! Lines:", len(final_app_code.splitlines()))

Code output
Verified app.py! Lines: 2022

Here is the complete, fixed app.py with background_js and content_js properly defined inside build_kai_extension_zip() and all existing AFTERTHINK AI features intact.   
afterthink_ai_updated.py
+ 2

PY icon
app
"""
AFTERTHINK AI (Gemini Edition)

FEATURES INCLUDED
  1. 🌐 Multi-language  (UI in English, Hindi, Kannada, Spanish, French;
                         AI replies in 11 languages)
  2. 📜 Usage history   (session history + optional save to a file + download)
  3. 🖼️ Picture upload  (screenshots / pictures are sent to Gemini)
  4. 🎙️ Audio           (record or upload audio; Kai can understand it directly)
  5. 💬 Kai Anywhere    (multilingual chat with image/audio attachments + Chrome helper)

Install:
    pip install "streamlit>=1.41" "google-genai>=3.9.0" pillow
"""

import io
import re
import json
import wave
import hashlib
import zipfile
from datetime import datetime
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image


# ------------------------------------------------------------
# 🌙 DARK MODE: put config.toml inside ".streamlit" next to app.py.
# ------------------------------------------------------------
st.set_page_config(
    page_title="AFTERTHINK AI",
    page_icon="🛡️"
)


# ------------------------------------------------------------
# 🔑 LOAD API KEY & MODEL SETTINGS FROM STREAMLIT SECRETS
# ------------------------------------------------------------
HISTORY_PATH = Path(__file__).resolve().parent / "afterthink_history.json"

API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()

MODEL_NAME = st.secrets.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
TTS_MODEL = st.secrets.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts").strip()
TTS_VOICE = st.secrets.get("GEMINI_TTS_VOICE", "Aoede").strip()

MAX_AUDIO_MB = 10
MAX_HISTORY = 200


# ------------------------------------------------------------
# 🌐 LANGUAGES
# ------------------------------------------------------------
LANGUAGES = {
    "English": "English",
    "हिन्दी": "Hindi",
    "ಕನ್ನಡ": "Kannada",
    "Español": "Spanish",
    "Français": "French",
    "தமிழ்": "Tamil",
    "తెలుగు": "Telugu",
    "বাংলা": "Bengali",
    "मराठी": "Marathi",
    "Deutsch": "German",
    "Português": "Portuguese",
}

UI = {
    # ----------------------------------------------------- ENGLISH
    "English": {
        "lang_label": "🌐 Language",
        "filters": "🎛️ Filters",
        "gradient_theme": "Gradient theme",
        "visual_filter": "Visual filter",
        "frosted": "Frosted-glass cards (blur filter)",
        "dna_filter": "🔐 Digital DNA scan filter",
        "look_for": "What should we look for?",
        "cat_passwords": "Passwords & codes",
        "cat_contact": "Contact details",
        "cat_school": "School / place",
        "ai_settings": "🤖 AI settings",
        "ai_on": "AI mode on ✨ (Gemini key loaded from Streamlit secrets)",
        "ai_no_key": "No GEMINI_API_KEY found in Streamlit secrets. The app uses simple keyword mode.",
        "history_settings": "📜 History",
        "save_history": "Save history on this device (file)",
        "save_history_help": "Off by default. Only turn this on if you are the only person using this computer.",
        "hero_tag": "Think Before You Click",
        "hero_sub": "Your personal digital safety and emotional well-being companion.",
        "h_situation": "🌍 Tell us your situation",
        "describe": "Describe an online situation:",
        "placeholder": "Example: A friend is asking me for my password...",
        "attach": "📎 Add a picture or your voice (optional)",
        "upload_img": "Upload a screenshot or picture",
        "img_caption": "Your picture",
        "img_privacy": "Tip: hide names, faces, phone numbers and addresses before uploading.",
        "record_audio": "🎙️ Record a voice note",
        "upload_audio": "Or upload / drag & drop an audio file",
        "rec_unavailable": "Recording needs Streamlit 1.39 or newer. You can still upload an audio file.",
        "audio_big": "That audio file is too big (max {mb} MB).",
        "transcribing": "Listening to your voice note...",
        "transcript": "📝 Voice note says:",
        "audio_fail": "Could not understand the audio. Please try again.",
        "voice_tag": "Voice note",
        "tag_image": "[picture attached]",
        "tag_voice": "[voice note]",
        "need_situation": "Please enter a situation, picture or voice note first.",
        "thinking": "AFTERTHINK AI is thinking...",
        "ai_unavailable": "AI is unavailable right now, so keyword mode was used instead. ({err})",
        "h1": "💜 1. Emotion Radar",
        "btn_understand": "Understand the situation",
        "signals": "Possible emotional signals",
        "pressure": "⚠️ This situation may involve pressure.",
        "right_no": "You have the right to say no and set personal boundaries.",
        "think_feel": "Think about how this situation makes you feel. Your feelings matter.",
        "h2": "🔮 2. LIFECAST AI",
        "btn_futures": "Explore possible futures",
        "three_paths": "Three possible decision paths",
        "path_a": "PATH A",
        "path_b": "PATH B",
        "path_c": "PATH C",
        "path_a_fb": "Pause and think before responding.",
        "path_b_fb": "Set a respectful personal boundary.",
        "path_c_fb": "Ask a trusted adult for support.",
        "caption_scen": "These are possible scenarios, not predictions.",
        "h3": "🔐 3. Digital DNA",
        "sample_post": "Enter a sample social media post:",
        "post_ph": "Example: I study at ABC School...",
        "upload_post_img": "Or upload a screenshot of a post",
        "btn_dna": "Check my digital footprint",
        "need_post": "Please enter a sample post or upload a screenshot.",
        "need_cat": "Pick at least one category in the sidebar filter.",
        "found_info": "Possible personal information detected: ",
        "ai_review": "AI review: ",
        "no_sens_ai": "No obvious sensitive information detected by the AI. This does not guarantee privacy.",
        "no_sens_kw": "No obvious sensitive keywords detected. This does not guarantee privacy.",
        "risk_level": "Privacy risk level: {pct}%",
        "safer": "Safer version: ",
        "h4": "🌉 4. Human Bridge",
        "btn_reply": "Create a respectful reply",
        "suggested": "Suggested reply: ",
        "reply_fb": "I understand your point of view, but I would like my boundaries to be respected. Can we discuss this calmly?",
        "h5": "🎮 5. Consent Lab",
        "consent_q": "Your friend asks for your account password. What do you do?",
        "ans_choose": "Choose an answer",
        "ans_share": "Share my password",
        "ans_refuse": "Politely refuse",
        "ans_adult": "Ask a trusted adult for help",
        "btn_check": "Check my answer",
        "pick_answer": "Please select an answer.",
        "bad": "Not a safe choice! Keep your password private.",
        "good1": "Excellent! You protected your account.",
        "good2": "Good decision! A trusted adult can help.",
        "h6": "💬 6. Chat with Kai",
        "kai_intro": "🤗 Hi! I am Kai, your friendly AI buddy for staying safe online. Ask me anything! I am an AI, not a doctor. If you feel unsafe, tell a grown-up you trust right now.",
        "kai_greeting": "Hi, I'm Kai! 🤖💜 What is on your mind today?",
        "starter_0": "Someone sent me a mean message",
        "starter_1": "A friend asked for my password",
        "starter_2": "I feel left out online",
        "starter_3": "Is this link safe to click?",
        "kai_input": "Talk to Kai...",
        "kai_ph": "Example: Someone keeps leaving me out of our group chat",
        "send": "Send 💬",
        "kai_need_key": "I need GEMINI_API_KEY in Streamlit secrets to chat. 🔑 Until then, remember: pause, do not reply, and tell a grown-up you trust. 💜",
        "kai_fail": "Oh no, I had a problem and could not answer. 😕 Please try again in a moment.",
        "kai_problem": "Kai had a problem. ({err})",
        "kai_typing": "Kai is typing...",
        "kai_alert": "💜 You matter. Please tell a trusted grown-up right now, like a parent, teacher or school counselor, or call your local helpline.",
        "new_chat": "🧹 New chat with Kai",
        "h7": "📜 7. My usage history",
        "hist_empty": "Nothing here yet. Try a feature above!",
        "hist_show": "Show:",
        "hist_all": "All features",
        "hist_you": "You said",
        "hist_ai": "Result",
        "hist_download": "⬇️ Download history",
        "hist_clear": "🗑️ Clear history",
        "hist_privacy": "History stays only in this browser session, unless you turned on saving in the sidebar. Pictures and audio are never stored, only text.",
        "f_emotion": "Emotion Radar",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "Digital DNA",
        "f_bridge": "Human Bridge",
        "f_consent": "Consent Lab",
        "f_kai": "Chat with Kai",
        "footer_cap": "Think wisely. Stay safe. Protect your well-being.",
    },
    # ----------------------------------------------------- HINDI
    "हिन्दी": {
        "lang_label": "🌐 भाषा",
        "filters": "🎛️ फ़िल्टर",
        "gradient_theme": "ग्रेडिएंट थीम",
        "visual_filter": "विज़ुअल फ़िल्टर",
        "frosted": "फ्रॉस्टेड-ग्लास कार्ड (ब्लर)",
        "dna_filter": "🔐 डिजिटल DNA स्कैन फ़िल्टर",
        "look_for": "हम क्या खोजें?",
        "cat_passwords": "पासवर्ड और कोड",
        "cat_contact": "संपर्क जानकारी",
        "cat_school": "स्कूल / जगह",
        "ai_settings": "🤖 AI सेटिंग्स",
        "ai_on": "AI मोड चालू ✨ (Gemini की Streamlit secrets से मिली)",
        "ai_no_key": "Streamlit secrets में GEMINI_API_KEY नहीं मिली। ऐप सरल कीवर्ड मोड में चलेगा।",
        "history_settings": "📜 इतिहास",
        "save_history": "इतिहास इस डिवाइस पर सेव करें (फ़ाइल)",
        "save_history_help": "डिफ़ॉल्ट रूप से बंद। इसे तभी चालू करें जब इस कंप्यूटर को सिर्फ़ आप इस्तेमाल करते हों।",
        "hero_tag": "क्लिक करने से पहले सोचें",
        "hero_sub": "आपका अपना डिजिटल सुरक्षा और भावनात्मक भलाई का साथी।",
        "h_situation": "🌍 अपनी स्थिति बताइए",
        "describe": "किसी ऑनलाइन स्थिति के बारे में लिखिए:",
        "placeholder": "उदाहरण: एक दोस्त मुझसे मेरा पासवर्ड माँग रहा है...",
        "attach": "📎 तस्वीर या अपनी आवाज़ जोड़ें (वैकल्पिक)",
        "upload_img": "स्क्रीनशॉट या तस्वीर अपलोड करें",
        "img_caption": "आपकी तस्वीर",
        "img_privacy": "सुझाव: अपलोड करने से पहले नाम, चेहरे, फ़ोन नंबर और पते छिपा दें।",
        "record_audio": "🎙️ वॉइस नोट रिकॉर्ड करें",
        "upload_audio": "या ऑडियो फ़ाइल अपलोड करें / खींचकर छोड़ें",
        "rec_unavailable": "रिकॉर्डिंग के लिए Streamlit 1.39 या नया चाहिए। आप ऑडियो फ़ाइल अपलोड कर सकते हैं।",
        "audio_big": "यह ऑडियो फ़ाइल बहुत बड़ी है (अधिकतम {mb} MB)।",
        "transcribing": "आपका वॉइस नोट सुना जा रहा है...",
        "transcript": "📝 वॉइस नोट में कहा गया:",
        "audio_fail": "ऑडियो समझ नहीं आया। कृपया फिर से कोशिश करें।",
        "voice_tag": "वॉइस नोट",
        "tag_image": "[तस्वीर जुड़ी है]",
        "tag_voice": "[वॉइस नोट]",
        "need_situation": "कृपया पहले कोई स्थिति, तस्वीर या वॉइस नोट दें।",
        "thinking": "AFTERTHINK AI सोच रहा है...",
        "ai_unavailable": "AI अभी उपलब्ध नहीं है, इसलिए कीवर्ड मोड इस्तेमाल हुआ। ({err})",
        "h1": "💜 1. इमोशन रडार",
        "btn_understand": "स्थिति समझें",
        "signals": "संभावित भावनात्मक संकेत",
        "pressure": "⚠️ इस स्थिति में दबाव हो सकता है।",
        "right_no": "आपको ना कहने और अपनी सीमाएँ तय करने का अधिकार है।",
        "think_feel": "सोचिए कि यह स्थिति आपको कैसा महसूस कराती है। आपकी भावनाएँ मायने रखती हैं।",
        "h2": "🔮 2. लाइफकास्ट AI",
        "btn_futures": "संभावित भविष्य देखें",
        "three_paths": "निर्णय के तीन संभावित रास्ते",
        "path_a": "रास्ता A",
        "path_b": "रास्ता B",
        "path_c": "रास्ता C",
        "path_a_fb": "जवाब देने से पहले रुकें और सोचें।",
        "path_b_fb": "सम्मानपूर्वक अपनी सीमा तय करें।",
        "path_c_fb": "किसी भरोसेमंद बड़े से मदद माँगें।",
        "caption_scen": "ये संभावित परिदृश्य हैं, भविष्यवाणियाँ नहीं।",
        "h3": "🔐 3. डिजिटल DNA",
        "sample_post": "सोशल मीडिया पोस्ट का नमूना लिखें:",
        "post_ph": "उदाहरण: मैं ABC स्कूल में पढ़ता हूँ...",
        "upload_post_img": "या पोस्ट का स्क्रीनशॉट अपलोड करें",
        "btn_dna": "मेरा डिजिटल फ़ुटप्रिंट जाँचें",
        "need_post": "कृपया पोस्ट लिखें या स्क्रीनशॉट अपलोड करें।",
        "need_cat": "साइडबार फ़िल्टर में कम से कम एक श्रेणी चुनें।",
        "found_info": "संभावित निजी जानकारी मिली: ",
        "ai_review": "AI समीक्षा: ",
        "no_sens_ai": "AI को कोई स्पष्ट संवेदनशील जानकारी नहीं मिली। इसका मतलब पूरी गोपनीयता की गारंटी नहीं है।",
        "no_sens_kw": "कोई स्पष्ट संवेदनशील कीवर्ड नहीं मिला। इसका मतलब पूरी गोपनीयता की गारंटी नहीं है।",
        "risk_level": "गोपनीयता जोखिम स्तर: {pct}%",
        "safer": "ज़्यादा सुरक्षित रूप: ",
        "h4": "🌉 4. ह्यूमन ब्रिज",
        "btn_reply": "सम्मानजनक जवाब बनाएँ",
        "suggested": "सुझाया गया जवाब: ",
        "reply_fb": "मैं आपकी बात समझता/समझती हूँ, लेकिन मैं चाहता/चाहती हूँ कि मेरी सीमाओं का सम्मान किया जाए। क्या हम इस पर शांति से बात कर सकते हैं?",
        "h5": "🎮 5. कंसेंट लैब",
        "consent_q": "आपका दोस्त आपके अकाउंट का पासवर्ड माँगता है। आप क्या करेंगे?",
        "ans_choose": "एक जवाब चुनें",
        "ans_share": "अपना पासवर्ड बता दूँगा/दूँगी",
        "ans_refuse": "विनम्रता से मना कर दूँगा/दूँगी",
        "ans_adult": "किसी भरोसेमंद बड़े से मदद लूँगा/लूँगी",
        "btn_check": "मेरा जवाब जाँचें",
        "pick_answer": "कृपया एक जवाब चुनें।",
        "bad": "यह सुरक्षित विकल्प नहीं है! अपना पासवर्ड निजी रखें।",
        "good1": "बहुत बढ़िया! आपने अपना अकाउंट सुरक्षित रखा।",
        "good2": "अच्छा फ़ैसला! कोई भरोसेमंद बड़ा मदद कर सकता है।",
        "h6": "💬 6. काई से बात करें",
        "kai_intro": "🤗 नमस्ते! मैं काई हूँ, ऑनलाइन सुरक्षित रहने में आपका दोस्ताना AI साथी। कुछ भी पूछिए! मैं AI हूँ, डॉक्टर नहीं। अगर आप असुरक्षित महसूस करें, तो अभी किसी भरोसेमंद बड़े को बताइए।",
        "kai_greeting": "नमस्ते, मैं काई हूँ! 🤖💜 आज आपके मन में क्या है?",
        "starter_0": "किसी ने मुझे बुरा मैसेज भेजा",
        "starter_1": "एक दोस्त ने मेरा पासवर्ड माँगा",
        "starter_2": "मुझे ऑनलाइन अकेला महसूस होता है",
        "starter_3": "क्या यह लिंक खोलना सुरक्षित है?",
        "kai_input": "काई से बात करें...",
        "kai_ph": "उदाहरण: कोई मुझे हमारे ग्रुप चैट से बाहर रखता है",
        "send": "भेजें 💬",
        "kai_need_key": "बात करने के लिए मुझे Streamlit secrets में GEMINI_API_KEY चाहिए। 🔑 तब तक याद रखें: रुकें, जवाब न दें, और किसी भरोसेमंद बड़े को बताएँ। 💜",
        "kai_fail": "अरे, मुझसे कुछ गड़बड़ हो गई और मैं जवाब नहीं दे सका। 😕 कृपया थोड़ी देर में फिर कोशिश करें।",
        "kai_problem": "काई को समस्या हुई। ({err})",
        "kai_typing": "काई लिख रहा है...",
        "kai_alert": "💜 आप मायने रखते हैं। कृपया अभी किसी भरोसेमंद बड़े को बताइए, जैसे माता-पिता, शिक्षक या स्कूल काउंसलर, या अपनी स्थानीय हेल्पलाइन पर कॉल करें।",
        "new_chat": "🧹 काई के साथ नई चैट",
        "h7": "📜 7. मेरा उपयोग इतिहास",
        "hist_empty": "अभी यहाँ कुछ नहीं है। ऊपर कोई फ़ीचर आज़माइए!",
        "hist_show": "दिखाएँ:",
        "hist_all": "सभी फ़ीचर",
        "hist_you": "आपने कहा",
        "hist_ai": "नतीजा",
        "hist_download": "⬇️ इतिहास डाउनलोड करें",
        "hist_clear": "🗑️ इतिहास मिटाएँ",
        "hist_privacy": "इतिहास सिर्फ़ इस ब्राउज़र सेशन में रहता है, जब तक आपने साइडबार में सेव करना चालू न किया हो। तस्वीरें और ऑडियो कभी सेव नहीं होते, सिर्फ़ टेक्स्ट।",
        "f_emotion": "इमोशन रडार",
        "f_lifecast": "लाइफकास्ट AI",
        "f_dna": "डिजिटल DNA",
        "f_bridge": "ह्यूमन ब्रिज",
        "f_consent": "कंसेंट लैब",
        "f_kai": "काई से चैट",
        "footer_cap": "समझदारी से सोचें। सुरक्षित रहें। अपनी भलाई की रक्षा करें।",
    },
    # ----------------------------------------------------- KANNADA
    "ಕನ್ನಡ": {
        "lang_label": "🌐 ಭಾಷೆ",
        "filters": "🎛️ ಫಿಲ್ಟರ್‌ಗಳು",
        "gradient_theme": "ಗ್ರೇಡಿಯಂಟ್ ಥೀಮ್",
        "visual_filter": "ವಿಷುಯಲ್ ಫಿಲ್ಟರ್",
        "frosted": "ಫ್ರಾಸ್ಟೆಡ್-ಗ್ಲಾಸ್ ಕಾರ್ಡ್‌ಗಳು (ಬ್ಲರ್)",
        "dna_filter": "🔐 ಡಿಜಿಟಲ್ DNA ಸ್ಕ್ಯಾನ್ ಫಿಲ್ಟರ್",
        "look_for": "ನಾವು ಏನನ್ನು ಹುಡುಕಬೇಕು?",
        "cat_passwords": "ಪಾಸ್‌ವರ್ಡ್ ಮತ್ತು ಕೋಡ್‌ಗಳು",
        "cat_contact": "ಸಂಪರ್ಕ ವಿವರಗಳು",
        "cat_school": "ಶಾಲೆ / ಸ್ಥಳ",
        "ai_settings": "🤖 AI ಸೆಟ್ಟಿಂಗ್‌ಗಳು",
        "ai_on": "AI ಮೋಡ್ ಆನ್ ✨ (Streamlit secrets ನಿಂದ Gemini ಕೀ ಸಿಕ್ಕಿದೆ)",
        "ai_no_key": "Streamlit secrets ನಲ್ಲಿ GEMINI_API_KEY ಇಲ್ಲ. ಆ್ಯಪ್ ಸರಳ ಕೀವರ್ಡ್ ಮೋಡ್‌ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ.",
        "history_settings": "📜 ಇತಿಹಾಸ",
        "save_history": "ಇತಿಹಾಸವನ್ನು ಈ ಸಾಧನದಲ್ಲಿ ಉಳಿಸಿ (ಫೈಲ್)",
        "save_history_help": "ಡೀಫಾಲ್ಟ್ ಆಗಿ ಆಫ್. ಈ ಕಂಪ್ಯೂಟರ್ ಅನ್ನು ನೀವೊಬ್ಬರೇ ಬಳಸಿದರೆ ಮಾತ್ರ ಆನ್ ಮಾಡಿ.",
        "hero_tag": "ಕ್ಲಿಕ್ ಮಾಡುವ ಮುನ್ನ ಯೋಚಿಸಿ",
        "hero_sub": "ನಿಮ್ಮ ವೈಯಕ್ತಿಕ ಡಿಜಿಟಲ್ ಸುರಕ್ಷತೆ ಮತ್ತು ಭಾವನಾತ್ಮಕ ಯೋಗಕ್ಷೇಮದ ಸಂಗಾತಿ.",
        "h_situation": "🌍 ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿ ಹೇಳಿ",
        "describe": "ಆನ್‌ಲೈನ್ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿ:",
        "placeholder": "ಉದಾಹರಣೆ: ಒಬ್ಬ ಸ್ನೇಹಿತ ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳುತ್ತಿದ್ದಾನೆ...",
        "attach": "📎 ಚಿತ್ರ ಅಥವಾ ನಿಮ್ಮ ಧ್ವನಿ ಸೇರಿಸಿ (ಐಚ್ಛಿಕ)",
        "upload_img": "ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "img_caption": "ನಿಮ್ಮ ಚಿತ್ರ",
        "img_privacy": "ಸಲಹೆ: ಅಪ್‌ಲೋಡ್ ಮಾಡುವ ಮುನ್ನ ಹೆಸರುಗಳು, ಮುಖಗಳು, ಫೋನ್ ಸಂಖ್ಯೆ ಮತ್ತು ವಿಳಾಸಗಳನ್ನು ಮರೆಮಾಡಿ.",
        "record_audio": "🎙️ ಧ್ವನಿ ಟಿಪ್ಪಣಿ ರೆಕಾರ್ಡ್ ಮಾಡಿ",
        "upload_audio": "ಅಥವಾ ಆಡಿಯೋ ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ / ಎಳೆದು ಬಿಡಿ",
        "rec_unavailable": "ರೆಕಾರ್ಡಿಂಗ್‌ಗೆ Streamlit 1.39 ಅಥವಾ ಹೊಸದು ಬೇಕು. ನೀವು ಆಡಿಯೋ ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು.",
        "audio_big": "ಆ ಆಡಿಯೋ ಫೈಲ್ ತುಂಬಾ ದೊಡ್ಡದಾಗಿದೆ (ಗರಿಷ್ಠ {mb} MB).",
        "transcribing": "ನಿಮ್ಮ ಧ್ವನಿ ಟಿಪ್ಪಣಿಯನ್ನು ಕೇಳಲಾಗುತ್ತಿದೆ...",
        "transcript": "📝 ಧ್ವನಿ ಟಿಪ್ಪಣಿಯಲ್ಲಿ ಹೇಳಿದ್ದು:",
        "audio_fail": "ಆಡಿಯೋ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "voice_tag": "ಧ್ವನಿ ಟಿಪ್ಪಣಿ",
        "tag_image": "[ಚಿತ್ರ ಸೇರಿಸಲಾಗಿದೆ]",
        "tag_voice": "[ಧ್ವನಿ ಟಿಪ್ಪಣಿ]",
        "need_situation": "ದಯವಿಟ್ಟು ಮೊದಲು ಪರಿಸ್ಥಿತಿ, ಚಿತ್ರ ಅಥವಾ ಧ್ವನಿ ಟಿಪ್ಪಣಿ ನೀಡಿ.",
        "thinking": "AFTERTHINK AI ಯೋಚಿಸುತ್ತಿದೆ...",
        "ai_unavailable": "AI ಈಗ ಲಭ್ಯವಿಲ್ಲ, ಆದ್ದರಿಂದ ಕೀವರ್ಡ್ ಮೋಡ್ ಬಳಸಲಾಯಿತು. ({err})",
        "h1": "💜 1. ಎಮೋಷನ್ ರಾಡಾರ್",
        "btn_understand": "ಪರಿಸ್ಥಿತಿಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ",
        "signals": "ಸಂಭಾವ್ಯ ಭಾವನಾತ್ಮಕ ಸೂಚನೆಗಳು",
        "pressure": "⚠️ ಈ ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ ಒತ್ತಡ ಇರಬಹುದು.",
        "right_no": "ಇಲ್ಲ ಎನ್ನುವ ಮತ್ತು ನಿಮ್ಮ ಮಿತಿಗಳನ್ನು ಹೊಂದಿಸುವ ಹಕ್ಕು ನಿಮಗಿದೆ.",
        "think_feel": "ಈ ಪರಿಸ್ಥಿತಿ ನಿಮಗೆ ಹೇಗೆ ಅನಿಸುತ್ತದೆ ಎಂದು ಯೋಚಿಸಿ. ನಿಮ್ಮ ಭಾವನೆಗಳು ಮುಖ್ಯ.",
        "h2": "🔮 2. ಲೈಫ್‌ಕಾಸ್ಟ್ AI",
        "btn_futures": "ಸಂಭಾವ್ಯ ಭವಿಷ್ಯಗಳನ್ನು ನೋಡಿ",
        "three_paths": "ನಿರ್ಧಾರದ ಮೂರು ಸಂಭಾವ್ಯ ದಾರಿಗಳು",
        "path_a": "ದಾರಿ A",
        "path_b": "ದಾರಿ B",
        "path_c": "ದಾರಿ C",
        "path_a_fb": "ಪ್ರತಿಕ್ರಿಯಿಸುವ ಮುನ್ನ ನಿಲ್ಲಿ ಮತ್ತು ಯೋಚಿಸಿ.",
        "path_b_fb": "ಗೌರವದಿಂದ ನಿಮ್ಮ ಮಿತಿಯನ್ನು ಹೊಂದಿಸಿ.",
        "path_c_fb": "ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರ ಸಹಾಯ ಕೇಳಿ.",
        "caption_scen": "ಇವು ಸಂಭಾವ್ಯ ಸನ್ನಿವೇಶಗಳು, ಭವಿಷ್ಯವಾಣಿಗಳಲ್ಲ.",
        "h3": "🔐 3. ಡಿಜಿಟಲ್ DNA",
        "sample_post": "ಸಾಮಾಜಿಕ ಮಾಧ್ಯಮ ಪೋಸ್ಟ್‌ನ ಮಾದರಿ ಬರೆಯಿರಿ:",
        "post_ph": "ಉದಾಹರಣೆ: ನಾನು ABC ಶಾಲೆಯಲ್ಲಿ ಓದುತ್ತೇನೆ...",
        "upload_post_img": "ಅಥವಾ ಪೋಸ್ಟ್‌ನ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "btn_dna": "ನನ್ನ ಡಿಜಿಟಲ್ ಹೆಜ್ಜೆಗುರುತು ಪರಿಶೀಲಿಸಿ",
        "need_post": "ದಯವಿಟ್ಟು ಪೋಸ್ಟ್ ಬರೆಯಿರಿ ಅಥವಾ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "need_cat": "ಸೈಡ್‌ಬಾರ್ ಫಿಲ್ಟರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ ಒಂದು ವರ್ಗ ಆರಿಸಿ.",
        "found_info": "ಸಂಭಾವ್ಯ ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ ಪತ್ತೆಯಾಗಿದೆ: ",
        "ai_review": "AI ವಿಮರ್ಶೆ: ",
        "no_sens_ai": "AI ಗೆ ಸ್ಪಷ್ಟ ಸೂಕ್ಷ್ಮ ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ. ಇದು ಗೌಪ್ಯತೆಯ ಖಾತರಿಯಲ್ಲ.",
        "no_sens_kw": "ಸ್ಪಷ್ಟ ಸೂಕ್ಷ್ಮ ಕೀವರ್ಡ್‌ಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಇದು ಗೌಪ್ಯತೆಯ ಖಾತರಿಯಲ್ಲ.",
        "risk_level": "ಗೌಪ್ಯತೆ ಅಪಾಯ ಮಟ್ಟ: {pct}%",
        "safer": "ಹೆಚ್ಚು ಸುರಕ್ಷಿತ ರೂಪ: ",
        "h4": "🌉 4. ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್",
        "btn_reply": "ಗೌರವಯುತ ಉತ್ತರ ರಚಿಸಿ",
        "suggested": "ಸೂಚಿತ ಉತ್ತರ: ",
        "reply_fb": "ನಿಮ್ಮ ಮಾತು ನನಗೆ ಅರ್ಥವಾಗುತ್ತದೆ, ಆದರೆ ನನ್ನ ಮಿತಿಗಳನ್ನು ಗೌರವಿಸಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ. ನಾವು ಇದರ ಬಗ್ಗೆ ಶಾಂತವಾಗಿ ಮಾತನಾಡಬಹುದೇ?",
        "h5": "🎮 5. ಕನ್ಸೆಂಟ್ ಲ್ಯಾಬ್",
        "consent_q": "ನಿಮ್ಮ ಸ್ನೇಹಿತ ನಿಮ್ಮ ಖಾತೆಯ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳುತ್ತಾನೆ. ನೀವು ಏನು ಮಾಡುತ್ತೀರಿ?",
        "ans_choose": "ಒಂದು ಉತ್ತರ ಆರಿಸಿ",
        "ans_share": "ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಹಂಚಿಕೊಳ್ಳುತ್ತೇನೆ",
        "ans_refuse": "ಸೌಜನ್ಯದಿಂದ ನಿರಾಕರಿಸುತ್ತೇನೆ",
        "ans_adult": "ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರ ಸಹಾಯ ಕೇಳುತ್ತೇನೆ",
        "btn_check": "ನನ್ನ ಉತ್ತರ ಪರಿಶೀಲಿಸಿ",
        "pick_answer": "ದಯವಿಟ್ಟು ಒಂದು ಉತ್ತರ ಆರಿಸಿ.",
        "bad": "ಇದು ಸುರಕ್ಷಿತ ಆಯ್ಕೆಯಲ್ಲ! ನಿಮ್ಮ ಪಾಸ್‌ವರ್ಡ್ ಖಾಸಗಿಯಾಗಿರಲಿ.",
        "good1": "ಅದ್ಭುತ! ನೀವು ನಿಮ್ಮ ಖಾತೆಯನ್ನು ರಕ್ಷಿಸಿದಿರಿ.",
        "good2": "ಒಳ್ಳೆಯ ನಿರ್ಧಾರ! ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರು ಸಹಾಯ ಮಾಡಬಹುದು.",
        "h6": "💬 6. ಕೈ ಜೊತೆ ಚಾಟ್ ಮಾಡಿ",
        "kai_intro": "🤗 ನಮಸ್ಕಾರ! ನಾನು ಕೈ, ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಸುರಕ್ಷಿತವಾಗಿರಲು ನಿಮ್ಮ ಸ್ನೇಹಪರ AI ಗೆಳೆಯ. ಏನು ಬೇಕಾದರೂ ಕೇಳಿ! ನಾನು AI, ವೈದ್ಯನಲ್ಲ. ನಿಮಗೆ ಅಸುರಕ್ಷಿತ ಅನಿಸಿದರೆ, ಈಗಲೇ ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ.",
        "kai_greeting": "ನಮಸ್ಕಾರ, ನಾನು ಕೈ! 🤖💜 ಇಂದು ನಿಮ್ಮ ಮನಸ್ಸಿನಲ್ಲಿ ಏನಿದೆ?",
        "starter_0": "ಯಾರೋ ನನಗೆ ಕೆಟ್ಟ ಸಂದೇಶ ಕಳುಹಿಸಿದರು",
        "starter_1": "ಒಬ್ಬ ಸ್ನೇಹಿತ ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳಿದ",
        "starter_2": "ನನಗೆ ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಒಂಟಿ ಅನಿಸುತ್ತಿದೆ",
        "starter_3": "ಈ ಲಿಂಕ್ ಕ್ಲಿಕ್ ಮಾಡಲು ಸುರಕ್ಷಿತವೇ?",
        "kai_input": "ಕೈ ಜೊತೆ ಮಾತಾಡಿ...",
        "kai_ph": "ಉದಾಹರಣೆ: ಯಾರೋ ನನ್ನನ್ನು ನಮ್ಮ ಗ್ರೂಪ್ ಚಾಟ್‌ನಿಂದ ಹೊರಗಿಡುತ್ತಿದ್ದಾರೆ",
        "send": "ಕಳುಹಿಸಿ 💬",
        "kai_need_key": "ಚಾಟ್ ಮಾಡಲು ನನಗೆ Streamlit secrets ನಲ್ಲಿ GEMINI_API_KEY ಬೇಕು. 🔑 ಅಲ್ಲಿಯವರೆಗೆ ನೆನಪಿಡಿ: ನಿಲ್ಲಿ, ಉತ್ತರಿಸಬೇಡಿ, ಮತ್ತು ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ. 💜",
        "kai_fail": "ಅಯ್ಯೋ, ನನಗೆ ಸಮಸ್ಯೆಯಾಯಿತು, ಉತ್ತರಿಸಲು ಆಗಲಿಲ್ಲ. 😕 ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "kai_problem": "ಕೈ ಗೆ ಸಮಸ್ಯೆಯಾಯಿತು. ({err})",
        "kai_typing": "ಕೈ ಬರೆಯುತ್ತಿದೆ...",
        "kai_alert": "💜 ನೀವು ಮುಖ್ಯ. ದಯವಿಟ್ಟು ಈಗಲೇ ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ, ಪೋಷಕರು, ಶಿಕ್ಷಕರು ಅಥವಾ ಶಾಲಾ ಸಲಹೆಗಾರರು, ಅಥವಾ ನಿಮ್ಮ ಸ್ಥಳೀಯ ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ.",
        "new_chat": "🧹 ಕೈ ಜೊತೆ ಹೊಸ ಚಾಟ್",
        "h7": "📜 7. ನನ್ನ ಬಳಕೆಯ ಇತಿಹಾಸ",
        "hist_empty": "ಇನ್ನೂ ಏನೂ ಇಲ್ಲ. ಮೇಲಿನ ಯಾವುದಾದರೂ ವೈಶಿಷ್ಟ್ಯ ಪ್ರಯತ್ನಿಸಿ!",
        "hist_show": "ತೋರಿಸಿ:",
        "hist_all": "ಎಲ್ಲಾ ವೈಶಿಷ್ಟ್ಯಗಳು",
        "hist_you": "ನೀವು ಹೇಳಿದ್ದು",
        "hist_ai": "ಫಲಿತಾಂಶ",
        "hist_download": "⬇️ ಇತಿಹಾಸ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
        "hist_clear": "🗑️ ಇತಿಹಾಸ ಅಳಿಸಿ",
        "hist_privacy": "ಸೈಡ್‌ಬಾರ್‌ನಲ್ಲಿ ಉಳಿಸುವುದನ್ನು ಆನ್ ಮಾಡದಿದ್ದರೆ ಇತಿಹಾಸ ಈ ಬ್ರೌಸರ್ ಸೆಷನ್‌ನಲ್ಲಿ ಮಾತ್ರ ಇರುತ್ತದೆ. ಚಿತ್ರಗಳು ಮತ್ತು ಆಡಿಯೋ ಎಂದಿಗೂ ಉಳಿಸಲ್ಪಡುವುದಿಲ್ಲ, ಕೇವಲ ಪಠ್ಯ.",
        "f_emotion": "ಎಮೋಷನ್ ರಾಡಾರ್",
        "f_lifecast": "ಲೈಫ್‌ಕಾಸ್ಟ್ AI",
        "f_dna": "ಡಿಜಿಟಲ್ DNA",
        "f_bridge": "ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್",
        "f_consent": "ಕನ್ಸೆಂಟ್ ಲ್ಯಾಬ್",
        "f_kai": "ಕೈ ಜೊತೆ ಚಾಟ್",
        "footer_cap": "ಬುದ್ಧಿವಂತಿಕೆಯಿಂದ ಯೋಚಿಸಿ. ಸುರಕ್ಷಿತವಾಗಿರಿ. ನಿಮ್ಮ ಯೋಗಕ್ಷೇಮ ರಕ್ಷಿಸಿ.",
    },
    # ----------------------------------------------------- SPANISH
    "Español": {
        "lang_label": "🌐 Idioma",
        "filters": "🎛️ Filtros",
        "gradient_theme": "Tema de degradado",
        "visual_filter": "Filtro visual",
        "frosted": "Tarjetas de cristal esmerilado (desenfoque)",
        "dna_filter": "🔐 Filtro de escaneo de ADN digital",
        "look_for": "¿Qué debemos buscar?",
        "cat_passwords": "Contraseñas y códigos",
        "cat_contact": "Datos de contacto",
        "cat_school": "Escuela / lugar",
        "ai_settings": "🤖 Ajustes de IA",
        "ai_on": "Modo IA activado ✨ (clave de Gemini cargada desde Streamlit secrets)",
        "ai_no_key": "No se encontró GEMINI_API_KEY en Streamlit secrets. La app usa el modo simple de palabras clave.",
        "history_settings": "📜 Historial",
        "save_history": "Guardar historial en este dispositivo (archivo)",
        "save_history_help": "Desactivado por defecto. Actívalo solo si eres la única persona que usa este ordenador.",
        "hero_tag": "Piensa antes de hacer clic",
        "hero_sub": "Tu compañero personal de seguridad digital y bienestar emocional.",
        "h_situation": "🌍 Cuéntanos tu situación",
        "describe": "Describe una situación en línea:",
        "placeholder": "Ejemplo: Un amigo me está pidiendo mi contraseña...",
        "attach": "📎 Añade una imagen o tu voz (opcional)",
        "upload_img": "Sube una captura o imagen",
        "img_caption": "Tu imagen",
        "img_privacy": "Consejo: oculta nombres, caras, teléfonos y direcciones antes de subirla.",
        "record_audio": "🎙️ Graba una nota de voz",
        "upload_audio": "O sube / arrastra un archivo de audio",
        "rec_unavailable": "La grabación necesita Streamlit 1.39 o superior. Aún puedes subir un archivo de audio.",
        "audio_big": "Ese archivo de audio es demasiado grande (máx. {mb} MB).",
        "transcribing": "Escuchando tu nota de voz...",
        "transcript": "📝 La nota de voz dice:",
        "audio_fail": "No se pudo entender el audio. Inténtalo de nuevo.",
        "voice_tag": "Nota de voz",
        "tag_image": "[imagen adjunta]",
        "tag_voice": "[nota de voz]",
        "need_situation": "Primero escribe una situación, sube una imagen o graba una nota de voz.",
        "thinking": "AFTERTHINK AI está pensando...",
        "ai_unavailable": "La IA no está disponible ahora, así que se usó el modo de palabras clave. ({err})",
        "h1": "💜 1. Radar de emociones",
        "btn_understand": "Entender la situación",
        "signals": "Posibles señales emocionales",
        "pressure": "⚠️ Esta situación podría implicar presión.",
        "right_no": "Tienes derecho a decir que no y a poner límites personales.",
        "think_feel": "Piensa en cómo te hace sentir esta situación. Tus sentimientos importan.",
        "h2": "🔮 2. LIFECAST AI",
        "btn_futures": "Explorar posibles futuros",
        "three_paths": "Tres posibles caminos de decisión",
        "path_a": "CAMINO A",
        "path_b": "CAMINO B",
        "path_c": "CAMINO C",
        "path_a_fb": "Haz una pausa y piensa antes de responder.",
        "path_b_fb": "Pon un límite personal con respeto.",
        "path_c_fb": "Pide apoyo a un adulto de confianza.",
        "caption_scen": "Son escenarios posibles, no predicciones.",
        "h3": "🔐 3. ADN digital",
        "sample_post": "Escribe una publicación de ejemplo de redes sociales:",
        "post_ph": "Ejemplo: Estudio en la escuela ABC...",
        "upload_post_img": "O sube una captura de una publicación",
        "btn_dna": "Revisar mi huella digital",
        "need_post": "Escribe una publicación de ejemplo o sube una captura.",
        "need_cat": "Elige al menos una categoría en el filtro de la barra lateral.",
        "found_info": "Posible información personal detectada: ",
        "ai_review": "Revisión de la IA: ",
        "no_sens_ai": "La IA no detectó información sensible evidente. Esto no garantiza la privacidad.",
        "no_sens_kw": "No se detectaron palabras clave sensibles evidentes. Esto no garantiza la privacidad.",
        "risk_level": "Nivel de riesgo de privacidad: {pct}%",
        "safer": "Versión más segura: ",
        "h4": "🌉 4. Puente humano",
        "btn_reply": "Crear una respuesta respetuosa",
        "suggested": "Respuesta sugerida: ",
        "reply_fb": "Entiendo tu punto de vista, pero me gustaría que se respeten mis límites. ¿Podemos hablarlo con calma?",
        "h5": "🎮 5. Laboratorio de consentimiento",
        "consent_q": "Un amigo te pide la contraseña de tu cuenta. ¿Qué haces?",
        "ans_choose": "Elige una respuesta",
        "ans_share": "Compartir mi contraseña",
        "ans_refuse": "Negarme con amabilidad",
        "ans_adult": "Pedir ayuda a un adulto de confianza",
        "btn_check": "Comprobar mi respuesta",
        "pick_answer": "Selecciona una respuesta.",
        "bad": "¡No es una opción segura! Mantén tu contraseña en privado.",
        "good1": "¡Excelente! Protegiste tu cuenta.",
        "good2": "¡Buena decisión! Un adulto de confianza puede ayudar.",
        "h6": "💬 6. Chatea con Kai",
        "kai_intro": "🤗 ¡Hola! Soy Kai, tu amigo de IA para mantenerte seguro en línea. ¡Pregúntame lo que quieras! Soy una IA, no un médico. Si te sientes inseguro, díselo ahora mismo a un adulto de confianza.",
        "kai_greeting": "¡Hola, soy Kai! 🤖💜 ¿Qué tienes en mente hoy?",
        "starter_0": "Alguien me envió un mensaje cruel",
        "starter_1": "Un amigo me pidió mi contraseña",
        "starter_2": "Me siento excluido en línea",
        "starter_3": "¿Es seguro hacer clic en este enlace?",
        "kai_input": "Habla con Kai...",
        "kai_ph": "Ejemplo: Alguien me deja fuera del chat del grupo",
        "send": "Enviar 💬",
        "kai_need_key": "Necesito GEMINI_API_KEY en Streamlit secrets para chatear. 🔑 Mientras tanto, recuerda: haz una pausa, no respondas y cuéntaselo a un adulto de confianza. 💜",
        "kai_fail": "Oh no, tuve un problema y no pude responder. 😕 Inténtalo de nuevo en un momento.",
        "kai_problem": "Kai tuvo un problema. ({err})",
        "kai_typing": "Kai está escribiendo...",
        "kai_alert": "💜 Tú importas. Cuéntaselo ahora mismo a un adulto de confianza, como tus padres, un profesor o el orientador escolar, o llama a tu línea de ayuda local.",
        "new_chat": "🧹 Nuevo chat con Kai",
        "h7": "📜 7. Mi historial de uso",
        "hist_empty": "Aún no hay nada. ¡Prueba una función de arriba!",
        "hist_show": "Mostrar:",
        "hist_all": "Todas las funciones",
        "hist_you": "Tú dijiste",
        "hist_ai": "Resultado",
        "hist_download": "⬇️ Descargar historial",
        "hist_clear": "🗑️ Borrar historial",
        "hist_privacy": "El historial solo permanece en esta sesión del navegador, salvo que actives el guardado en la barra lateral. Las imágenes y el audio nunca se guardan, solo el texto.",
        "f_emotion": "Radar de emociones",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "ADN digital",
        "f_bridge": "Puente humano",
        "f_consent": "Laboratorio de consentimiento",
        "f_kai": "Chat con Kai",
        "footer_cap": "Piensa con sabiduría. Mantente seguro. Protege tu bienestar.",
    },
    # ----------------------------------------------------- FRENCH
    "Français": {
        "lang_label": "🌐 Langue",
        "filters": "🎛️ Filtres",
        "gradient_theme": "Thème dégradé",
        "visual_filter": "Filtre visuel",
        "frosted": "Cartes en verre dépoli (flou)",
        "dna_filter": "🔐 Filtre d'analyse ADN numérique",
        "look_for": "Que devons-nous chercher ?",
        "cat_passwords": "Mots de passe et codes",
        "cat_contact": "Coordonnées",
        "cat_school": "École / lieu",
        "ai_settings": "🤖 Réglages IA",
        "ai_on": "Mode IA activé ✨ (clé Gemini chargée depuis Streamlit secrets)",
        "ai_no_key": "Aucune clé GEMINI_API_KEY trouvée dans Streamlit secrets. L'application utilise le mode simple par mots-clés.",
        "history_settings": "📜 Historique",
        "save_history": "Enregistrer l'historique sur cet appareil (fichier)",
        "save_history_help": "Désactivé par défaut. Activez-le seulement si vous êtes la seule personne à utiliser cet ordinateur.",
        "hero_tag": "Réfléchis avant de cliquer",
        "hero_sub": "Ton compagnon personnel de sécurité numérique et de bien-être émotionnel.",
        "h_situation": "🌍 Raconte-nous ta situation",
        "describe": "Décris une situation en ligne :",
        "placeholder": "Exemple : Un ami me demande mon mot de passe...",
        "attach": "📎 Ajoute une image ou ta voix (facultatif)",
        "upload_img": "Téléverse une capture d'écran ou une image",
        "img_caption": "Ton image",
        "img_privacy": "Astuce : cache les noms, visages, numéros de téléphone et adresses avant de téléverser.",
        "record_audio": "🎙️ Enregistre un message vocal",
        "upload_audio": "Ou téléverse / glisse un fichier audio",
        "rec_unavailable": "L'enregistrement demande Streamlit 1.39 ou plus récent. Tu peux quand même téléverser un fichier audio.",
        "audio_big": "Ce fichier audio est trop volumineux (max {mb} Mo).",
        "transcribing": "J'écoute ton message vocal...",
        "transcript": "📝 Le message vocal dit :",
        "audio_fail": "Impossible de comprendre l'audio. Réessaie.",
        "voice_tag": "Message vocal",
        "tag_image": "[image jointe]",
        "tag_voice": "[message vocal]",
        "need_situation": "Saisis d'abord une situation, une image ou un message vocal.",
        "thinking": "AFTERTHINK AI réfléchit...",
        "ai_unavailable": "L'IA n'est pas disponible pour le moment, le mode mots-clés a donc été utilisé. ({err})",
        "h1": "💜 1. Radar des émotions",
        "btn_understand": "Comprendre la situation",
        "signals": "Signaux émotionnels possibles",
        "pressure": "⚠️ Cette situation peut impliquer de la pression.",
        "right_no": "Tu as le droit de dire non et de fixer tes limites personnelles.",
        "think_feel": "Pense à ce que cette situation te fait ressentir. Tes sentiments comptent.",
        "h2": "🔮 2. LIFECAST AI",
        "btn_futures": "Explorer les futurs possibles",
        "three_paths": "Trois chemins de décision possibles",
        "path_a": "CHEMIN A",
        "path_b": "CHEMIN B",
        "path_c": "CHEMIN C",
        "path_a_fb": "Fais une pause et réfléchis avant de répondre.",
        "path_b_fb": "Fixe une limite personnelle avec respect.",
        "path_c_fb": "Demande l'aide d'un adulte de confiance.",
        "caption_scen": "Ce sont des scénarios possibles, pas des prédictions.",
        "h3": "🔐 3. ADN numérique",
        "sample_post": "Saisis un exemple de publication sur les réseaux sociaux :",
        "post_ph": "Exemple : J'étudie à l'école ABC...",
        "upload_post_img": "Ou téléverse une capture d'une publication",
        "btn_dna": "Vérifier mon empreinte numérique",
        "need_post": "Saisis une publication ou téléverse une capture d'écran.",
        "need_cat": "Choisis au moins une catégorie dans le filtre de la barre latérale.",
        "found_info": "Informations personnelles possibles détectées : ",
        "ai_review": "Analyse de l'IA : ",
        "no_sens_ai": "L'IA n'a détecté aucune information sensible évidente. Cela ne garantit pas la confidentialité.",
        "no_sens_kw": "Aucun mot-clé sensible évident détecté. Cela ne garantit pas la confidentialité.",
        "risk_level": "Niveau de risque pour la vie privée : {pct}%",
        "safer": "Version plus sûre : ",
        "h4": "🌉 4. Pont humain",
        "btn_reply": "Créer une réponse respectueuse",
        "suggested": "Réponse suggérée : ",
        "reply_fb": "Je comprends ton point de vue, mais j'aimerais que mes limites soient respectées. Pouvons-nous en discuter calmement ?",
        "h5": "🎮 5. Labo du consentement",
        "consent_q": "Ton ami te demande le mot de passe de ton compte. Que fais-tu ?",
        "ans_choose": "Choisis une réponse",
        "ans_share": "Partager mon mot de passe",
        "ans_refuse": "Refuser poliment",
        "ans_adult": "Demander l'aide d'un adulte de confiance",
        "btn_check": "Vérifier ma réponse",
        "pick_answer": "Sélectionne une réponse.",
        "bad": "Ce n'est pas un choix sûr ! Garde ton mot de passe privé.",
        "good1": "Excellent ! Tu as protégé ton compte.",
        "good2": "Bonne décision ! Un adulte de confiance peut aider.",
        "h6": "💬 6. Discute avec Kai",
        "kai_intro": "🤗 Salut ! Je suis Kai, ton copain IA pour rester en sécurité en ligne. Pose-moi toutes tes questions ! Je suis une IA, pas un médecin. Si tu te sens en danger, parle tout de suite à un adulte de confiance.",
        "kai_greeting": "Salut, je suis Kai ! 🤖💜 À quoi penses-tu aujourd'hui ?",
        "starter_0": "Quelqu'un m'a envoyé un message méchant",
        "starter_1": "Un ami m'a demandé mon mot de passe",
        "starter_2": "Je me sens exclu en ligne",
        "starter_3": "Ce lien est-il sûr ?",
        "kai_input": "Parle à Kai...",
        "kai_ph": "Exemple : Quelqu'un me laisse toujours de côté dans notre groupe de discussion",
        "send": "Envoyer 💬",
        "kai_need_key": "J'ai besoin de GEMINI_API_KEY dans Streamlit secrets pour discuter. 🔑 En attendant, souviens-toi : fais une pause, ne réponds pas et parle à un adulte de confiance. 💜",
        "kai_fail": "Oh non, j'ai eu un problème et je n'ai pas pu répondre. 😕 Réessaie dans un instant.",
        "kai_problem": "Kai a eu un problème. ({err})",
        "kai_typing": "Kai écrit...",
        "kai_alert": "💜 Tu comptes. Parle tout de suite à un adulte de confiance, comme un parent, un enseignant ou le conseiller de l'école, ou appelle ta ligne d'aide locale.",
        "new_chat": "🧹 Nouvelle discussion avec Kai",
        "h7": "📜 7. Mon historique d'utilisation",
        "hist_empty": "Rien ici pour l'instant. Essaie une fonction ci-dessus !",
        "hist_show": "Afficher :",
        "hist_all": "Toutes les fonctions",
        "hist_you": "Tu as dit",
        "hist_ai": "Résultat",
        "hist_download": "⬇️ Télécharger l'historique",
        "hist_clear": "🗑️ Effacer l'historique",
        "hist_privacy": "L'historique reste uniquement dans cette session du navigateur, sauf si tu as activé l'enregistrement dans la barre latérale. Les images et l'audio ne sont jamais conservés, seulement le texte.",
        "f_emotion": "Radar des émotions",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "ADN numérique",
        "f_bridge": "Pont humain",
        "f_consent": "Labo du consentement",
        "f_kai": "Discussion avec Kai",
        "footer_cap": "Réfléchis bien. Reste en sécurité. Protège ton bien-être.",
    },
}


# ------------------------------------------------------------
# 🌐 LANGUAGE PICKER
# ------------------------------------------------------------
lang_display = st.sidebar.selectbox(
    UI["English"]["lang_label"],
    list(LANGUAGES.keys()),
    key="lang_display",
)
ai_language = LANGUAGES[lang_display]
ui_lang = lang_display if lang_display in UI else "English"


def t(key, **kwargs):
    """Translate a UI string (falls back to English if missing)."""
    text = UI.get(ui_lang, {}).get(key) or UI["English"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def lang_note():
    """Tells Gemini which language to write in."""
    return (
        f"Write every text value / reply in {ai_language}. "
        "Keep JSON keys exactly as given (in English)."
    )


# ------------------------------------------------------------
# SIDEBAR FILTERS
# ------------------------------------------------------------
st.sidebar.markdown("---")
st.sidebar.header(t("filters"))

theme = st.sidebar.selectbox(
    t("gradient_theme"),
    ["Aurora", "Sunset", "Ocean", "Midnight",
     "Cyberpunk", "Emerald", "Galaxy", "Fire", "Candy Night"]
)

visual_filter = st.sidebar.selectbox(
    t("visual_filter"),
    ["None", "Soft glow", "Dreamy (hue shift)", "Calm (muted)", "Vivid"]
)

blur_cards = st.sidebar.checkbox(t("frosted"), value=True)

st.sidebar.markdown("---")
st.sidebar.subheader(t("dna_filter"))

ALL_CATEGORIES = {
    "passwords": ["password", "otp", "pin"],
    "contact": ["phone number", "address", "email"],
    "school": ["school", "location", "college"],
}

selected_categories = st.sidebar.multiselect(
    t("look_for"),
    list(ALL_CATEGORIES.keys()),
    default=list(ALL_CATEGORIES.keys()),
    format_func=lambda k: t("cat_" + k),
)


# ------------------------------------------------------------
# GEMINI SETUP
# ------------------------------------------------------------
st.sidebar.markdown("---")
st.sidebar.subheader(t("ai_settings"))

api_key = API_KEY
key_is_set = bool(api_key)

if key_is_set:
    st.sidebar.success(t("ai_on"))
else:
    st.sidebar.warning(t("ai_no_key"))

# History settings
st.sidebar.markdown("---")
st.sidebar.subheader(t("history_settings"))
persist_history = st.sidebar.checkbox(
    t("save_history"), value=False, help=t("save_history_help")
)


SYSTEM_PROMPT = (
    "You are AFTERTHINK AI, a warm, calm digital safety and emotional "
    "well-being companion for teens and young people. Be supportive, "
    "non-judgmental and practical. Never shame the user. Encourage "
    "boundaries, pausing before acting, and talking to a trusted adult. "
    "If the situation suggests serious danger, harassment, blackmail or "
    "self-harm, clearly encourage contacting a trusted adult or local "
    "emergency or helpline services. Give possibilities, never certainties. "
    "If a picture is attached, use it only as context about the online "
    "situation and never try to identify real people from their faces. "
    "Keep answers short and easy to read."
)


# ------------------------------------------------------------
# 🤖 KAI (chatbot) SETTINGS
# ------------------------------------------------------------
KAI_PROMPT = (
    "You are Kai, a friendly, calm AI buddy inside the AFTERTHINK AI "
    "website. You help kids and teens stay safe online: cyberbullying, "
    "scams, passwords, privacy, peer pressure, and feeling left out or "
    "upset. You are an AI, not a doctor or therapist; say so if asked. "
    "Use simple, kind language and short sentences that a 10-year-old can "
    "understand. First listen and say you understand. Never blame or shame. "
    "Give 1 or 2 small, safe ideas at a time (pause, do not reply, block "
    "and report, save a screenshot, talk to a trusted adult, say no "
    "politely). Ask only one gentle question at a time. Use a few emojis. "
    "If someone talks about being in danger, being hurt, blackmail, or "
    "hurting themselves, stay calm, say they matter, and clearly ask them "
    "to tell a trusted adult or a local helpline right now. Never ask for "
    "private info like passwords, address or school name. Keep replies "
    "under 120 words."
)

KAI_CRISIS_WORDS = [
    # English
    "hurt myself", "kill myself", "want to die", "suicide",
    "end my life", "cut myself", "no reason to live", "blackmail",
    # Hindi
    "आत्महत्या", "मरना चाहता", "मरना चाहती", "खुद को नुकसान", "ब्लैकमेल",
    # Kannada
    "ಆತ್ಮಹತ್ಯೆ", "ಸಾಯಬೇಕು", "ಬ್ಲ್ಯಾಕ್‌ಮೇಲ್",
    # Spanish
    "suicidio", "quiero morir", "hacerme daño", "chantaje",
    # French
    "veux mourir", "me faire du mal", "chantage", "me suicider",
]


def is_crisis(text):
    low = (text or "").lower()
    return any(word in low for word in KAI_CRISIS_WORDS)


def show_crisis_if_needed(text):
    if is_crisis(text):
        st.error(t("kai_alert"))


# ------------------------------------------------------------
# 📜 USAGE HISTORY
# ------------------------------------------------------------
def load_history_file():
    try:
        if HISTORY_PATH.exists():
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data[-MAX_HISTORY:]
    except Exception:
        pass
    return []


def save_history_file():
    if not persist_history:
        return
    try:
        HISTORY_PATH.write_text(
            json.dumps(st.session_state.history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


if "history" not in st.session_state:
    st.session_state.history = load_history_file() if persist_history else []
elif persist_history and not st.session_state.get("history_loaded_from_file"):
    old = load_history_file()
    st.session_state.history = (old + st.session_state.history)[-MAX_HISTORY:]
    st.session_state.history_loaded_from_file = True


def log_history(feature, user_input, output):
    """Store a text-only record of what the user did."""
    st.session_state.history.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "feature": feature,
        "language": lang_display,
        "input": (user_input or "")[:400],
        "output": (output or "")[:800],
    })
    st.session_state.history = st.session_state.history[-MAX_HISTORY:]
    save_history_file()


# ------------------------------------------------------------
# 🤖 GEMINI AI HELPERS
# ------------------------------------------------------------
@st.cache_resource
def _cached_gemini_client(key: str):
    return genai.Client(
        api_key=key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


def get_client():
    """Return a cached v1beta Gemini client when an API key is configured."""
    if not key_is_set:
        return None
    return _cached_gemini_client(api_key)


def _pcm_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1, sample_width: int = 2) -> bytes:
    """Wrap raw 16-bit signed PCM audio bytes in a standard WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _normalize_audio_payload(raw_bytes: bytes, mime: str):
    """Ensure raw PCM/L16 audio has a WAV header so browsers can play it."""
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raw_bytes = bytes(raw_bytes)
    data = bytes(raw_bytes)
    clean_mime = (mime or "audio/wav").split(";")[0].strip().lower()

    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return data, "audio/wav"

    sample_rate = 24000
    rate_match = re.search(r"rate=(\d+)", (mime or "").lower())
    if rate_match:
        try:
            sample_rate = int(rate_match.group(1))
        except ValueError:
            sample_rate = 24000

    if clean_mime in ("audio/l16", "audio/pcm", "application/octet-stream", "") or clean_mime.startswith("audio/l16") or clean_mime.startswith("audio/pcm"):
        return _pcm_to_wav_bytes(data, sample_rate=sample_rate), "audio/wav"

    return data, clean_mime


def _image_to_part(image):
    """Convert a PIL image into a Gemini inline bytes Part."""
    if image is None:
        return None
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=88)
    return types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/jpeg")


def ask_ai(prompt, as_json=False, image=None):
    """Send a prompt and optional picture to Gemini. Returns text or None."""
    client = get_client()
    if client is None:
        return None
    try:
        contents = []
        image_part = _image_to_part(image)
        if image_part is not None:
            contents.append(image_part)
        contents.append(prompt)

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT + " " + lang_note(),
            temperature=0.7,
            response_mime_type="application/json" if as_json else "text/plain",
        )
        with st.spinner(t("thinking")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=config,
            )
        return (response.text or "").strip()
    except Exception as error:
        st.warning(t("ai_unavailable", err=type(error).__name__))
        return None


def ask_ai_json(prompt, image=None):
    """Ask Gemini for JSON and parse the returned object."""
    response_text = ask_ai(prompt, as_json=True, image=image)
    if response_text is None:
        return None
    try:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", response_text.strip())
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def ask_kai(history, image=None, audio_bytes=None, audio_mime=None):
    """Send Kai's multi-turn conversation and optional image/audio to Gemini."""
    client = get_client()
    if client is None:
        return None
    try:
        gemini_contents = []
        for index, item in enumerate(history):
            role = "model" if item.get("role") == "assistant" else "user"
            parts = [types.Part.from_text(text=item.get("content", ""))]
            # Attach media only to the newest user turn.
            if index == len(history) - 1 and role == "user":
                image_part = _image_to_part(image)
                if image_part is not None:
                    parts.append(image_part)
                if audio_bytes:
                    parts.append(types.Part.from_bytes(
                        data=audio_bytes,
                        mime_type=audio_mime or "audio/wav",
                    ))
                    parts.append(types.Part.from_text(
                        text="Understand the attached audio directly. Detect the language being spoken. "
                             "Reply in that same language. Do not require an English transcript."
                    ))
            gemini_contents.append(types.Content(role=role, parts=parts))

        language_rule = (
            "Automatically identify the language of the latest user message. "
            "Reply in exactly that same language, including when it is Hindi, Kannada, "
            "Tamil, Telugu, Bengali, Marathi, Spanish, French, German, Portuguese, "
            "English, or a mixture. If the message is mixed-language, naturally mirror "
            "the user's mix. Do not force the app's selected interface language. "
            "If the latest message is an image or audio, infer the language from any "
            "text or speech in it when possible."
        )
        config = types.GenerateContentConfig(
            system_instruction=KAI_PROMPT + " " + language_rule,
            temperature=0.8,
        )
        with st.spinner(t("kai_typing")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=gemini_contents,
                config=config,
            )
        return (response.text or "").strip()
    except Exception as error:
        st.warning(t("kai_problem", err=type(error).__name__))
        return None


def speak_kai(text_to_speak):
    """Generate speech for Kai using Gemini TTS."""
    client = get_client()
    if client is None or not text_to_speak.strip():
        return None
    try:
        with st.spinner("Kai is preparing a voice reply..."):
            response = client.models.generate_content(
                model=TTS_MODEL,
                contents=("Detect the language of the following text and speak it naturally in that same language. "
                          "Do not translate it. Text: " + text_to_speak[:3800]),
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=TTS_VOICE,
                            )
                        )
                    ),
                ),
            )
        candidates = getattr(response, "candidates", None) or []
        if candidates and candidates[0].content and candidates[0].content.parts:
            for part in candidates[0].content.parts:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    mime = getattr(inline, "mime_type", "") or "audio/wav"
                    return _normalize_audio_payload(inline.data, mime)
        return None
    except Exception as error:
        st.warning(f"Kai could not create the voice reply ({type(error).__name__}). Please try again.")
        return None


# ------------------------------------------------------------
# 🌐 KAI ANYWHERE: downloadable Chrome companion extension
# ------------------------------------------------------------
def build_kai_extension_zip():
    manifest = {
        "manifest_version": 3,
        "name": "Kai Anywhere - AFTERTHINK AI",
        "version": "1.2.0",
        "description": "Open Kai from supported webpages with an optional Website Access Mode toggle.",
        "permissions": ["storage", "tabs"],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        },
        "content_scripts": [{
            "matches": ["<all_urls>"],
            "js": ["content.js"],
            "run_at": "document_idle"
        }]
    }

    background_js = r'''chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message && message.type === 'OPEN_KAI_TAB' && typeof message.url === 'string') {
    chrome.tabs.create({ url: message.url, active: true }, (tab) => {
      if (chrome.runtime.lastError || !tab) {
        sendResponse({ ok: false, error: chrome.runtime.lastError?.message || 'Could not open tab' });
      } else {
        sendResponse({ ok: true, tabId: tab.id });
      }
    });
    return true;
  }
});'''

    content_js = r'''(() => {
  if (window.__afterthinkKaiInstalled) return;
  window.__afterthinkKaiInstalled = true;

  const getPrefs = () => new Promise(resolve => {
    chrome.storage.local.get(['kaiAppUrl', 'kaiWebsiteAccessMode'], data => {
      resolve({
        appUrl: data.kaiAppUrl || '',
        websiteAccessMode: Boolean(data.kaiWebsiteAccessMode)
      });
    });
  });

  const setPrefs = (patch) => new Promise(resolve => {
    chrome.storage.local.set(patch, () => resolve());
  });

  const dock = document.createElement('div');
  dock.setAttribute('data-afterthink-kai-dock', 'true');
  Object.assign(dock.style, {
    position: 'fixed', right: '22px', bottom: '22px', zIndex: '2147483647',
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 10px', borderRadius: '999px',
    background: 'rgba(15, 10, 35, 0.92)',
    border: '1px solid rgba(255, 255, 255, 0.24)',
    boxShadow: '0 6px 24px rgba(0, 0, 0, 0.4)',
    font: '600 13px system-ui, -apple-system, sans-serif', color: '#fff'
  });

  const modeBtn = document.createElement('button');
  modeBtn.type = 'button';
  Object.assign(modeBtn.style, {
    border: '1px solid rgba(255, 255, 255, 0.25)',
    borderRadius: '999px', padding: '7px 12px',
    cursor: 'pointer', font: '600 12px system-ui, -apple-system, sans-serif',
    color: '#fff', transition: 'background 0.15s ease, opacity 0.15s ease'
  });

  const askBtn = document.createElement('button');
  askBtn.type = 'button';
  askBtn.textContent = '💜 Ask Kai';
  askBtn.setAttribute('aria-label', 'Ask Kai');
  Object.assign(askBtn.style, {
    border: '0', borderRadius: '999px', padding: '10px 16px',
    background: 'linear-gradient(120deg,#6d28d9,#ec4899)', color: '#fff',
    font: '600 14px system-ui, -apple-system, sans-serif', cursor: 'pointer',
    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.3)'
  });

  let websiteAccessMode = false;

  const renderModeBtn = () => {
    if (websiteAccessMode) {
      modeBtn.textContent = '🌐 Site Access: ON';
      modeBtn.title = 'Website Access Mode is ON: Kai can read selected/page text and URL when you click Ask Kai. Click to turn OFF.';
      modeBtn.style.background = 'rgba(16, 185, 129, 0.28)';
      modeBtn.style.borderColor = 'rgba(52, 211, 153, 0.7)';
    } else {
      modeBtn.textContent = '🔒 Site Access: OFF';
      modeBtn.title = 'Website Access Mode is OFF: Kai will NOT access website text or URLs. Click to enable when you want.';
      modeBtn.style.background = 'rgba(255, 255, 255, 0.10)';
      modeBtn.style.borderColor = 'rgba(255, 255, 255, 0.22)';
    }
  };

  getPrefs().then(({ websiteAccessMode: savedMode }) => {
    websiteAccessMode = savedMode;
    renderModeBtn();
  });

  modeBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    websiteAccessMode = !websiteAccessMode;
    await setPrefs({ kaiWebsiteAccessMode: websiteAccessMode });
    renderModeBtn();
  });

  const buildTargetUrl = (rawUrl, canAccessSite, selected) => {
    const target = new URL(rawUrl.trim());
    if (canAccessSite) {
      if (selected) {
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this selected website text safely: ' + selected.slice(0, 5000)
        );
      } else {
        const pageSnippet = (document.body?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 3500);
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this webpage safely: ' + document.title + ' (' + location.href + ')' +
          (pageSnippet ? ' — Excerpt: ' + pageSnippet : '')
        );
      }
    } else {
      target.searchParams.set(
        'kai_prompt',
        'Hi Kai! Website Access Mode is currently OFF, so I am chatting without sharing this webpage.'
      );
    }
    return target.toString();
  };

  askBtn.addEventListener('click', async () => {
    const prefs = await getPrefs();
    const canAccessSite = Boolean(prefs.websiteAccessMode);
    const selected = canAccessSite ? (window.getSelection()?.toString() || '').trim() : '';

    let appUrl = (prefs.appUrl || '').trim();
    if (!appUrl) {
      const entered = prompt('Paste your deployed AFTERTHINK AI app URL (https://...):', '');
      if (!entered) return;
      appUrl = entered.trim();
      if (!/^https?:\/\//i.test(appUrl)) {
        alert('Please enter a full URL beginning with https:// or http://');
        return;
      }
      await setPrefs({ kaiAppUrl: appUrl });
    }

    let finalUrl = '';
    try {
      finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
    } catch (e) {
      alert('The saved app URL is not valid. Updating URL...');
      const resetUrl = prompt('Paste your valid deployed AFTERTHINK AI app URL (https://...):', appUrl);
      if (!resetUrl || !/^https?:\/\//i.test(resetUrl.trim())) return;
      appUrl = resetUrl.trim();
      await setPrefs({ kaiAppUrl: appUrl });
      try {
        finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
      } catch (e2) {
        alert('Could not open URL.');
        return;
      }
    }

    try {
      chrome.runtime.sendMessage({ type: 'OPEN_KAI_TAB', url: finalUrl }, (res) => {
        if (chrome.runtime.lastError || !res || !res.ok) {
          const link = document.createElement('a');
          link.href = finalUrl;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          document.body.appendChild(link);
          link.click();
          link.remove();
        }
      });
    } catch (e) {
      window.open(finalUrl, '_blank', 'noopener,noreferrer');
    }
  });

  dock.appendChild(modeBtn);
  dock.appendChild(askBtn);
  document.documentElement.appendChild(dock);
})();'''

    readme = """KAI ANYWHERE - INSTALLATION & WEBSITE ACCESS MODE

1. Extract this ZIP to a folder.
2. Open chrome://extensions in Google Chrome.
3. Turn on Developer mode.
4. Choose Load unpacked and select the extracted folder.
5. Open a normal webpage. A floating bar appears with:
   - 🔒 Site Access: OFF / 🌐 Site Access: ON (toggle Website Access Mode whenever you want)
   - 💜 Ask Kai (opens your deployed AFTERTHINK AI app in a new tab)
6. When Website Access Mode is OFF, no webpage text, selection, or URL is sent to Kai.
7. When Website Access Mode is ON, clicking Ask Kai sends your selected text (or page title, URL, and page excerpt if nothing is selected) to your deployed AFTERTHINK AI app.

The extension opens your own deployed AFTERTHINK AI app in a new tab; it does not contain your Gemini API key. The app must be deployed and reachable. Browser-internal pages (chrome://), Chrome Web Store pages, and some protected pages do not allow extensions to inject controls.
"""

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("background.js", background_js)
        archive.writestr("content.js", content_js)
        archive.writestr("README.txt", readme)
    return output.getvalue()
def to_text(value):
    """Turn anything the AI returns (text, dict, list) into plain text."""
    if value is None:
        return ""
    if isinstance(value, dict):
        return " ".join(to_text(v) for v in value.values())
    if isinstance(value, list):
        return "; ".join(to_text(v) for v in value)
    return str(value)


def to_percent(value):
    """Safely turn the AI's risk value into a 0-100 number."""
    try:
        number = float(str(value).replace("%", "").strip())
    except Exception:
        return 0
    return max(0, min(int(number), 100))


# ------------------------------------------------------------
# 🖼️ PICTURE + 🎙️ AUDIO HELPERS
# ------------------------------------------------------------
AUDIO_MIME = {
    "wav": "audio/wav",
    "mp3": "audio/mp3",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "aac": "audio/aac",
    "m4a": "audio/mp4",
    "webm": "audio/webm",
}


@st.cache_data(show_spinner=False)
def _load_image_from_bytes(raw_bytes: bytes):
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.thumbnail((1280, 1280))
        return img.convert("RGB")
    except Exception:
        return None


def load_image(uploaded):
    """Open an uploaded picture, shrink it, and return a cached PIL image."""
    if uploaded is None:
        return None
    return _load_image_from_bytes(uploaded.getvalue())


def transcribe(audio_bytes, mime):
    """Transcribe a voice note with Gemini. Cached per recording."""
    client = get_client()
    if client is None:
        return ""
    cache = st.session_state.setdefault("transcripts", {})
    digest = hashlib.md5(audio_bytes).hexdigest()
    if digest in cache:
        return cache[digest]
    try:
        with st.spinner(t("transcribing")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=[
                    types.Part.from_bytes(data=audio_bytes, mime_type=mime),
                    "Transcribe this voice note accurately. Return only the spoken words with no extra commentary.",
                ],
            )
        transcript = (response.text or "").strip()
    except Exception:
        st.warning(t("audio_fail"))
        transcript = ""
    cache[digest] = transcript
    return transcript


# ------------------------------------------------------------
# GRADIENT THEMES + CSS FILTERS
# ------------------------------------------------------------
THEMES = {
    "Aurora":   ("#1e1b4b", "#6d28d9", "#ec4899"),
    "Sunset":   ("#7c2d12", "#ea580c", "#f472b6"),
    "Ocean":    ("#0c4a6e", "#0891b2", "#34d399"),
    "Midnight": ("#020617", "#1e293b", "#6366f1"),
    "Cyberpunk": ("#0f0c29", "#7b2ff7", "#f107a3"),
    "Emerald": ("#021b1a", "#0f766e", "#22d3ee"),
    "Galaxy": ("#0b0b2b", "#3a1c71", "#d76d77"),
    "Fire": ("#1a0000", "#b91c1c", "#f59e0b"),
    "Candy Night": ("#2d1b4e", "#c026d3", "#38bdf8"),
}

FILTERS = {
    "None": "none",
    "Soft glow": "drop-shadow(0 0 12px rgba(255,255,255,0.45)) brightness(1.05)",
    "Dreamy (hue shift)": "hue-rotate(35deg) saturate(1.2)",
    "Calm (muted)": "saturate(0.7) brightness(0.95)",
    "Vivid": "saturate(1.6) contrast(1.05)",
}

c1, c2, c3 = THEMES[theme]
card_blur = "blur(10px)" if blur_cards else "none"

css = """
<style>
:root { color-scheme: dark; }
html, body, .stApp { color-scheme: dark; }
header[data-testid="stHeader"] { background: transparent !important; }

.stApp {
    background:
        linear-gradient(rgba(5, 5, 20, 0.55), rgba(5, 5, 20, 0.55)),
        linear-gradient(-45deg, __C1__, __C2__, __C3__, __C1__);
    background-size: 100% 100%, 400% 400%;
    background-attachment: fixed;
    animation: gradientShift 18s ease infinite;
}
@keyframes gradientShift {
    0%   { background-position: 0% 0%, 0% 50%; }
    50%  { background-position: 0% 0%, 100% 50%; }
    100% { background-position: 0% 0%, 0% 50%; }
}
@keyframes textShift {
    0%   { background-position: 0% 50%; }
    100% { background-position: 300% 50%; }
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(0,0,0,0.80), __C2__AA, rgba(0,0,0,0.80));
    backdrop-filter: blur(8px);
    border-right: 1px solid rgba(255,255,255,0.12);
}

.hero {
    padding: 28px 24px;
    border-radius: 20px;
    background: linear-gradient(120deg, __C2__, __C3__, __C1__, __C2__);
    background-size: 300% 300%;
    animation: gradientShift 12s ease infinite;
    border: 1px solid rgba(255,255,255,0.25);
    box-shadow: 0 10px 30px rgba(0,0,0,0.45), 0 0 40px __C3__66;
    text-align: center;
    margin-bottom: 18px;
    filter: __FILTER__;
}
.hero h1 {
    margin: 0;
    font-size: 2.6rem;
    background: linear-gradient(90deg, #ffffff, #fde68a, #fbcfe8, #a5f3fc, #ffffff);
    background-size: 300% 100%;
    animation: textShift 8s linear infinite;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p { color: #f5f3ff; margin: 6px 0 0 0; font-size: 1.05rem; }

.stApp h2 {
    background: linear-gradient(90deg, #ffffff, __C3__, #fde68a, #ffffff);
    background-size: 300% 100%;
    animation: textShift 10s linear infinite;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.stApp, .stApp p, .stApp label, .stMarkdown, .stCaption {
    color: #f8fafc !important;
}

div[data-baseweb="textarea"], div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {
    background: rgba(10, 10, 30, 0.55) !important;
    backdrop-filter: __BLUR__;
    border-radius: 12px !important;
    border: 1px solid rgba(255,255,255,0.22) !important;
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
}
div[data-baseweb="textarea"]:focus-within, div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: __C3__ !important;
    box-shadow: 0 0 14px __C3__99;
}
textarea, input { color: #ffffff !important; }

div[data-testid="stFileUploader"] section,
div[data-testid="stAudioInput"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px !important;
    border: 1px dashed rgba(255,255,255,0.30) !important;
}
div[data-testid="stExpander"] {
    background: rgba(10, 10, 30, 0.45);
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.18);
}

div[data-testid="stAlert"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.22);
    box-shadow: 0 4px 18px rgba(0,0,0,0.35);
}

div[data-testid="stChatMessage"] {
    background: rgba(10, 10, 30, 0.50);
    backdrop-filter: __BLUR__;
    border-radius: 16px;
    border: 1px solid rgba(255,255,255,0.18);
}
div[data-testid="stForm"] {
    border-color: rgba(255,255,255,0.25) !important;
    border-radius: 16px;
}

.stProgress > div > div > div > div,
div[data-testid="stProgress"] div[role="progressbar"] > div {
    background: linear-gradient(90deg, #34d399, #fbbf24, #f87171) !important;
}

div.stButton > button, div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stDownloadButton"] > button {
    background: linear-gradient(90deg, #8b5cf6, #ec4899, #f59e0b, #8b5cf6);
    background-size: 300% 100%;
    color: white;
    border: none;
    border-radius: 999px;
    padding: 0.55rem 1.4rem;
    font-weight: 600;
    box-shadow: 0 6px 16px rgba(0,0,0,0.4);
    transition: transform 0.15s ease, filter 0.15s ease, background-position 0.6s ease;
}
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stDownloadButton"] > button:hover {
    transform: translateY(-2px);
    background-position: 100% 0;
    filter: brightness(1.15) saturate(1.2) drop-shadow(0 0 8px rgba(236,72,153,0.8));
    color: white;
}

hr {
    border: 0 !important;
    height: 2px !important;
    background: linear-gradient(90deg, transparent, __C3__, __C2__, transparent) !important;
}

::-webkit-scrollbar { width: 10px; }
::-webkit-scrollbar-track { background: rgba(0,0,0,0.3); }
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, __C2__, __C3__);
    border-radius: 10px;
}
</style>
"""

css = (
    css.replace("__C1__", c1)
       .replace("__C2__", c2)
       .replace("__C3__", c3)
       .replace("__FILTER__", FILTERS[visual_filter])
       .replace("__BLUR__", card_blur)
)
st.markdown(css, unsafe_allow_html=True)


# ------------------------------------------------------------
# HERO
# ------------------------------------------------------------
st.markdown(
    f"""
    <div class="hero">
        <h1>🛡️ AFTERTHINK AI</h1>
        <p><b>{t("hero_tag")}</b></p>
        <p>{t("hero_sub")}</p>
    </div>
    """,
    unsafe_allow_html=True
)


# ------------------------------------------------------------
# USER INPUT  (text + picture + voice)
# ------------------------------------------------------------
st.header(t("h_situation"))

situation = st.text_area(
    t("describe"),
    placeholder=t("placeholder"),
    key="situation_text",
)

with st.expander(t("attach")):
    st.caption(t("img_privacy"))
    uploaded_image = st.file_uploader(
        t("upload_img"),
        type=["png", "jpg", "jpeg", "webp"],
        key="situation_image",
    )
    situation_image = load_image(uploaded_image)
    if situation_image is not None:
        st.image(situation_image, caption=t("img_caption"), width=320)

    recorded_audio = None
    if hasattr(st, "audio_input"):
        recorded_audio = st.audio_input(t("record_audio"), key="voice_rec")
    else:
        st.caption(t("rec_unavailable"))

    uploaded_audio = st.file_uploader(
        t("upload_audio"),
        type=list(AUDIO_MIME.keys()),
        key="voice_upload",
    )


def get_audio():
    """Returns (bytes, mime) of the recording or uploaded file, or None."""
    if recorded_audio is not None:
        return recorded_audio.getvalue(), "audio/wav"
    if uploaded_audio is not None:
        data = uploaded_audio.getvalue()
        if len(data) > MAX_AUDIO_MB * 1024 * 1024:
            st.warning(t("audio_big", mb=MAX_AUDIO_MB))
            return None
        ext = uploaded_audio.name.rsplit(".", 1)[-1].lower() if "." in uploaded_audio.name else "wav"
        return data, AUDIO_MIME.get(ext, "audio/wav")
    return None


def build_situation():
    """Typed text + the transcript of any voice note, as one string."""
    text = (situation or "").strip()
    audio = get_audio()
    if audio:
        spoken = transcribe(*audio)
        if spoken:
            st.caption(f"{t('transcript')} {spoken}")
            text = (text + "\n" if text else "") + f"[{t('voice_tag')}] {spoken}"
    return text


def describe_input(text, image):
    """Short text-only summary for the history log."""
    summary = text or ""
    if image is not None:
        summary += " " + t("tag_image")
    return summary.strip()


# FEATURE 1: EMOTION RADAR
st.header(t("h1"))

if st.button(t("btn_understand")):
    full_situation = build_situation()
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        st.subheader(t("signals"))

        result = ask_ai_json(
            "Analyse this online situation described by a young person:\n"
            f"\"{full_situation}\"\n\n"
            f"{lang_note()}\n"
            "Reply ONLY with JSON using these keys, where every value is "
            "plain text except \"pressure\":\n"
            "\"emotions\": a short sentence naming the emotions the person "
            "may be feeling,\n"
            "\"pressure\": true or false (is someone pressuring, "
            "manipulating, threatening or excluding them?),\n"
            "\"explanation\": 1-2 sentences on what is really going on,\n"
            "\"advice\": 1-2 sentences reminding them of their right to "
            "boundaries and a calm next step.",
            image=situation_image,
        )

        if result:
            lines = []
            if result.get("pressure") is True or \
                    str(result.get("pressure")).lower() == "true":
                st.write(t("pressure"))
                lines.append(t("pressure"))
            for part in (
                "💭 " + to_text(result.get("emotions")),
                to_text(result.get("explanation")),
                to_text(result.get("advice")),
            ):
                st.write(part)
                lines.append(part)
            output = " ".join(lines)
        else:
            message = full_situation.lower()
            if any(word in message for word in
                   ["pressure", "force", "must", "threat",
                    "exclude", "password"]):
                st.write(t("pressure"))
                st.write(t("right_no"))
                output = t("pressure") + " " + t("right_no")
            else:
                st.write(t("think_feel"))
                output = t("think_feel")

        log_history("f_emotion", describe_input(full_situation, situation_image), output)


# FEATURE 2: LIFECAST AI
st.header(t("h2"))

if st.button(t("btn_futures")):
    full_situation = build_situation()
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        st.subheader(t("three_paths"))

        result = ask_ai_json(
            "A young person describes this online situation:\n"
            f"\"{full_situation}\"\n\n"
            f"{lang_note()}\n"
            "Predict three possible decision paths and what could realistically "
            "happen next for each. Reply ONLY with JSON using these keys, "
            "where every value is a plain text string (not an object):\n"
            "\"path_a\": pause and think before responding, with the likely "
            "outcome (2 sentences),\n"
            "\"path_b\": set a respectful personal boundary, with the likely "
            "outcome (2 sentences),\n"
            "\"path_c\": ask a trusted adult for support, with the likely "
            "outcome (2 sentences).",
            image=situation_image,
        )

        if result:
            a = f"{t('path_a')}: " + to_text(result.get("path_a"))
            b = f"{t('path_b')}: " + to_text(result.get("path_b"))
            c = f"{t('path_c')}: " + to_text(result.get("path_c"))
        else:
            a = f"{t('path_a')}: " + t("path_a_fb")
            b = f"{t('path_b')}: " + t("path_b_fb")
            c = f"{t('path_c')}: " + t("path_c_fb")

        st.success(a)
        st.info(b)
        st.warning(c)
        st.caption(t("caption_scen"))

        log_history("f_lifecast", describe_input(full_situation, situation_image),
                    " | ".join([a, b, c]))


# FEATURE 3: DIGITAL DNA
st.header(t("h3"))

post = st.text_area(
    t("sample_post"),
    placeholder=t("post_ph"),
    key="dna_post",
)

dna_upload = st.file_uploader(
    t("upload_post_img"),
    type=["png", "jpg", "jpeg", "webp"],
    key="dna_image",
)
dna_image = load_image(dna_upload)
if dna_image is not None:
    st.image(dna_image, caption=t("img_caption"), width=320)

if st.button(t("btn_dna")):
    if post.strip() == "" and dna_image is None:
        st.warning(t("need_post"))
    elif not selected_categories:
        st.warning(t("need_cat"))
    else:
        found = []
        for category in selected_categories:
            for word in ALL_CATEGORIES[category]:
                if word in post.lower():
                    found.append(word)

        ai_result = ask_ai_json(
            "Review this sample social media post and/or attached screenshot "
            "for privacy risks (personal info, location clues, school details, "
            "contact info, habits that could help a stranger find or "
            "manipulate the poster). Note that typed text may be empty if "
            "only a screenshot was uploaded:\n"
            f"\"{post}\"\n\n"
            f"{lang_note()}\n"
            "Reply ONLY with JSON using these keys:\n"
            "\"risk_percent\": integer 0-100,\n"
            "\"concerns\": a list of short plain text strings describing each "
            "risk (empty list if none),\n"
            "\"safer_version\": a plain text rewrite of the post that keeps the "
            "meaning but removes the risks.",
            image=dna_image,
        )

        output_parts = []

        if found:
            msg = t("found_info") + ", ".join(found)
            st.warning(msg)
            output_parts.append(msg)

        if ai_result:
            concerns = to_text(ai_result.get("concerns"))
            if concerns:
                st.warning(t("ai_review") + concerns)
                output_parts.append(t("ai_review") + concerns)
            elif not found:
                st.success(t("no_sens_ai"))
                output_parts.append(t("no_sens_ai"))
            percent = to_percent(ai_result.get("risk_percent"))
            label = t("risk_level", pct=percent)
            st.progress(percent / 100, text=label)
            output_parts.append(label)
            safer = to_text(ai_result.get("safer_version"))
            if safer:
                st.info(t("safer") + safer)
                output_parts.append(t("safer") + safer)
        elif found:
            risk = min(len(found) / 4, 1.0)
            label = t("risk_level", pct=int(risk * 100))
            st.progress(risk, text=label)
            output_parts.append(label)
        else:
            st.success(t("no_sens_kw"))
            output_parts.append(t("no_sens_kw"))

        log_history("f_dna", describe_input(post, dna_image), " | ".join(output_parts))


# FEATURE 4: HUMAN BRIDGE
st.header(t("h4"))

if st.button(t("btn_reply")):
    full_situation = build_situation()
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        reply = ask_ai(
            "A young person is in this online situation:\n"
            f"\"{full_situation}\"\n\n"
            "Write ONE short, respectful, calm message they could send in "
            "reply that sets a clear boundary without being rude or "
            f"escalating. {lang_note()} Return only the message text.",
            image=situation_image,
        )

        text_out = reply.strip() if reply else t("reply_fb")
        st.write(t("suggested") + text_out)
        log_history("f_bridge", describe_input(full_situation, situation_image), text_out)


# FEATURE 5: CONSENT LAB
st.header(t("h5"))

question = st.selectbox(
    t("consent_q"),
    ["choose", "share", "refuse", "adult"],
    format_func=lambda k: t("ans_" + k),
)

if st.button(t("btn_check")):
    if question == "choose":
        st.warning(t("pick_answer"))
    else:
        if question == "share":
            verdict = t("bad")
            st.error(verdict)
        elif question == "refuse":
            verdict = t("good1")
            st.success(verdict)
        else:
            verdict = t("good2")
            st.success(verdict)

        feedback = ask_ai(
            "A young person was asked: 'Your friend asks for your account "
            "password. What do you do?' and chose: "
            f"'{UI['English']['ans_' + question]}'. "
            "In 2 short, kind sentences, explain why this choice is or isn't "
            f"safe and what they could say to their friend. {lang_note()}"
        )
        output = verdict
        if feedback:
            st.caption("🤖 " + feedback.strip())
            output += " " + feedback.strip()

        log_history("f_consent", t("ans_" + question), output)


# FEATURE 6: CHAT WITH KAI
st.header(t("h6"))

st.info(t("kai_intro"))

if "kai_chat" not in st.session_state:
    st.session_state.kai_chat = []
if "kai_alert" not in st.session_state:
    st.session_state.kai_alert = False

# Extension launcher: installs as a floating helper on websites you choose.
st.markdown("**🌐 Kai Anywhere — use Kai from other websites**")
st.caption("Download the Chrome companion, install it once, and toggle Website Access Mode (ON/OFF) whenever you want Kai to access webpages.")
st.download_button(
    "⬇️ Get Kai Chrome Extension",
    data=build_kai_extension_zip(),
    file_name="kai_anywhere_chrome_extension.zip",
    mime="application/zip",
    help="After downloading, follow the included README to load it in Chrome.",
)

# A prompt passed from the Kai Anywhere extension is placed into the chat box.
try:
    extension_prompt = st.query_params.get("kai_prompt", "")
except Exception:
    extension_prompt = ""
if extension_prompt and not st.session_state.get("kai_extension_prompt_loaded"):
    st.session_state.kai_prefill = str(extension_prompt)[:5000]
    st.session_state.kai_extension_prompt_loaded = True

starter_choice = None
starter_cols = st.columns(2)
for i in range(4):
    starter_text = t(f"starter_{i}")
    if starter_cols[i % 2].button(starter_text, key=f"kai_starter_{i}"):
        starter_choice = starter_text

with st.form("kai_form", clear_on_submit=True):
    typed = st.text_input(
        t("kai_input"),
        placeholder=t("kai_ph"),
        value=st.session_state.pop("kai_prefill", ""),
    )
    kai_image_upload = st.file_uploader(
        "🖼️ Add an image to Kai (optional)",
        type=["png", "jpg", "jpeg", "webp"],
        key="kai_image_upload",
    )
    kai_audio_recording = st.audio_input("🎙️ Record audio for Kai (optional)", key="kai_audio_recording")
    kai_audio_upload = st.file_uploader(
        "Or upload / drag and drop an audio file",
        type=["wav", "mp3", "ogg", "flac", "aac", "m4a", "webm"],
        key="kai_audio_upload",
    )
    sent = st.form_submit_button(t("send"))

kai_image = load_image(kai_image_upload)
if kai_image is not None:
    st.image(kai_image, caption="Image attached to Kai", width=260)

kai_audio_source = kai_audio_recording or kai_audio_upload
kai_audio_bytes = kai_audio_source.getvalue() if kai_audio_source is not None else None
kai_audio_mime = getattr(kai_audio_source, "type", None) if kai_audio_source is not None else None
if kai_audio_bytes and len(kai_audio_bytes) > MAX_AUDIO_MB * 1024 * 1024:
    st.warning(t("audio_big", mb=MAX_AUDIO_MB))
    kai_audio_bytes = None

user_message = starter_choice or (typed.strip() if sent else "")
if sent and not user_message and (kai_image is not None or kai_audio_bytes):
    user_message = "Please look at the attached image and/or understand the attached audio, then help me."

if user_message:
    if is_crisis(user_message):
        st.session_state.kai_alert = True

    st.session_state.kai_chat.append(
        {"role": "user", "content": user_message}
    )

    if not key_is_set:
        kai_answer = t("kai_need_key")
    else:
        kai_answer = ask_kai(
            st.session_state.kai_chat,
            image=kai_image if sent else None,
            audio_bytes=kai_audio_bytes if sent else None,
            audio_mime=kai_audio_mime if sent else None,
        )
        if kai_answer is None:
            kai_answer = t("kai_fail")

    st.session_state.kai_chat.append(
        {"role": "assistant", "content": kai_answer.strip()}
    )
    attachment_note = " [image attached]" if kai_image is not None and sent else ""
    attachment_note += " [audio attached]" if kai_audio_bytes and sent else ""
    log_history("f_kai", user_message + attachment_note, kai_answer.strip())

if st.session_state.kai_alert:
    st.error(t("kai_alert"))

with st.chat_message("assistant", avatar="🤖"):
    st.write(t("kai_greeting"))

if "kai_audio" not in st.session_state:
    st.session_state.kai_audio = {}

for message_index, chat_message in enumerate(st.session_state.kai_chat):
    is_user = chat_message["role"] == "user"
    with st.chat_message(
        "user" if is_user else "assistant",
        avatar="🧒" if is_user else "🤖"
    ):
        st.write(chat_message["content"])
        if not is_user:
            if st.button("🔊 Kai, speak", key=f"kai_speak_{message_index}"):
                audio_result = speak_kai(chat_message["content"])
                if audio_result:
                    st.session_state.kai_audio[message_index] = audio_result
            if message_index in st.session_state.kai_audio:
                audio_bytes, audio_mime = st.session_state.kai_audio[message_index]
                st.audio(audio_bytes, format=audio_mime)

if st.button(t("new_chat")):
    st.session_state.kai_chat = []
    st.session_state.kai_alert = False
    st.session_state.kai_audio = {}
    st.rerun()


# FEATURE 7: USAGE HISTORY
st.header(t("h7"))
st.caption(t("hist_privacy"))

FEATURE_KEYS = ["f_emotion", "f_lifecast", "f_dna", "f_bridge", "f_consent", "f_kai"]

if not st.session_state.history:
    st.info(t("hist_empty"))
else:
    chosen = st.selectbox(
        t("hist_show"),
        ["all"] + FEATURE_KEYS,
        format_func=lambda k: t("hist_all") if k == "all" else t(k),
        key="hist_filter",
    )
    entries = [
        e for e in reversed(st.session_state.history)
        if chosen == "all" or e.get("feature") == chosen
    ]
    for entry in entries[:50]:
        title = f"{entry.get('time', '')}  ·  {t(entry.get('feature', ''))}"
        with st.expander(title):
            st.markdown(f"**{t('hist_you')}:** {entry.get('input', '')}")
            st.markdown(f"**{t('hist_ai')}:** {entry.get('output', '')}")

    col_a, col_b = st.columns(2)
    col_a.download_button(
        t("hist_download"),
        data=json.dumps(st.session_state.history, ensure_ascii=False, indent=2),
        file_name="afterthink_history.json",
        mime="application/json",
    )
    if col_b.button(t("hist_clear")):st.session_state.history = []
        save_history_file()
        st.rerun()


# FOOTER
st.divider()
st.write("💜 AFTERTHINK AI")
st.caption(t("footer_cap"))
