const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const user = tg?.initDataUnsafe?.user;
if (user?.first_name) {
  const brandSmall = document.querySelector('.brand-copy small');
  if (brandSmall) brandSmall.textContent = 'SALOM, ' + user.first_name.toUpperCase();
}
if (user?.photo_url) {
  const avatar = document.getElementById('avatar');
  avatar.textContent = '';
  avatar.style.backgroundImage = 'url("' + user.photo_url + '")';
  avatar.style.backgroundSize = 'cover';
}
const sections = {
  giveaway: ['Stars Giveaway', 'Faol giveawaylar va qatnashish shartlari shu yerda ko‘rsatiladi. Hozircha faol giveaway yo‘q.'],
  cases: ['Open Case', 'Case mukofotlari, ochiq ehtimolliklar va bepul ochish imkoniyatlari shu yerda bo‘ladi.'],
  games: ['Mini Games', 'Mini o‘yinlar va kunlik challenge’lar tez orada qo‘shiladi.'],
  rewards: ['My Rewards', 'Admin tasdiqlagan yutuqlaring va sovrin topshirish holati shu yerda ko‘rinadi.']
};
const panel = document.getElementById('contentPanel');
const dockItems = document.querySelectorAll('.dock-item');
function setActiveDock(page) {
  dockItems.forEach(item => {
    const active = item.dataset.page === page || (page === 'home' && item.dataset.dock === 'home');
    item.classList.toggle('active', active);
  });
}
function openSection(page) {
  const section = sections[page];
  if (!section) return;
  document.getElementById('panelTitle').textContent = section[0];
  document.getElementById('panelText').textContent = section[1];
  panel.hidden = false;
  setActiveDock(page);
  panel.scrollIntoView({behavior:'smooth', block:'center'});
}
document.querySelectorAll('[data-page]').forEach(button => {
  button.addEventListener('click', () => openSection(button.dataset.page));
});
document.querySelectorAll('[data-dock="home"]').forEach(link => {
  link.addEventListener('click', () => {
    panel.hidden = true;
    setActiveDock('home');
  });
});
document.getElementById('backButton').addEventListener('click', () => {
  panel.hidden = true;
  setActiveDock('home');
});
document.getElementById('dailyButton').addEventListener('click', () => {
  const message = 'Daily Bonus server bilan ulangandan keyin yoqiladi. Hozircha demo interfeys.';
  if (tg?.showAlert) tg.showAlert(message);
  else window.alert(message);
});
