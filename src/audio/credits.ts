/** The list of recordings and their licences (public/licenses/sounds.json), for the settings panel: fetched when it is opened. */
interface Credit { title: string; author?: string; licence?: string; licenceUrl?: string; page?: string }

const link = (text: string, url?: string) => {
  if (!url || !/^https:\/\//.test(url)) return document.createTextNode(text);
  const a = document.createElement('a');
  a.href = url; a.textContent = text; a.target = '_blank'; a.rel = 'noopener';
  return a;
};

export async function fillCredits(el: HTMLElement) {
  el.textContent = 'loading…';
  try {
    const r = await fetch(`${import.meta.env.BASE_URL}licenses/sounds.json`);
    if (!r.ok) throw new Error(String(r.status));
    const d = (await r.json()) as { note: string; files: Credit[] };
    el.textContent = d.note;
    for (const c of d.files) {
      const p = document.createElement('p');
      p.append(link(`“${c.title}”`, c.page), ` by ${c.author || 'unknown'}, `, link(c.licence ?? '', c.licenceUrl), ', edited');
      el.append(p);
    }
  } catch { el.textContent = 'The list could not be loaded: see /licenses/sounds.json'; }
}
