(() => {
  const input = document.getElementById('id_emoji');
  if (!input) return;
  const groups = {
    'Pantry': '🍚 🍞 🥚 🥛 🧈 🧀 🍜 🍝 🥫 🫙 🛢️ 🧂 🍯 🥜 🌶️ 🥣 🍪 🍫 🍬 🍿 🥖 🥐 🫘',
    'Drinks': '☕ 🍵 🧃 🥤 🧋 💧 🍺 🍷 🥂 🍼',
    'Fresh': '🍗 🥩 🥓 🍤 🐟 🦐 🥬 🥕 🌽 🥔 🍅 🧅 🧄 🥒 🍆 🍌 🍎 🍊 🍋 🍉 🍇 🍓 🥭 🍍 🥥 🍐 🍑',
    'Household': '🧼 🧴 🧽 🧹 🧺 🧻 🪥 🪒 🧯 🕯️ 💡 🔋 🗑️ 🪣 🚿 🧲 🔧',
    'Other': '🛒 🎁 📦 👶 🐶 🐱 🧸 🧦 👕 🎒 ✏️ 📚 🌱 💊 ⭐'
  };
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'btn btn-outline-secondary btn-sm mb-2';
  const label = () => { toggle.textContent = (input.value || '🛒') + '  Choose emoji'; };
  label();
  const box = document.createElement('div');
  box.className = 'emoji-panel mb-2';
  box.hidden = true;
  for (const [name, list] of Object.entries(groups)) {
    const h = document.createElement('div');
    h.className = 'small text-muted mt-1';
    h.textContent = name;
    box.append(h);
    for (const e of list.split(' ')) {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = e;
      b.addEventListener('click', () => { input.value = e; box.hidden = true; label(); });
      box.append(b);
    }
  }
  toggle.addEventListener('click', () => { box.hidden = !box.hidden; });
  input.addEventListener('input', label);
  input.after(toggle);
  toggle.after(box);
})();
