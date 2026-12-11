const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const user = tg?.initDataUnsafe?.user;
if (user?.first_name) document.querySelector('.brand-caption').textContent = 'SALOM, ' + user.first_name.toUpperCase();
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
document.querySelectorAll('[data-page]').forEach(button => button.addEventListener('click', () => {
  const [title, text] = sections[button.dataset.page];
  document.getElementById('panelTitle').textContent = title;
  document.getElementById('panelText').textContent = text;
  panel.hidden = false;
  panel.scrollIntoView({behavior:'smooth', block:'nearest'});
}));
document.getElementById('backButton').addEventListener('click', () => { panel.hidden = true; });
document.getElementById('dailyButton').addEventListener('click', () => {
  tg?.showAlert('Daily Bonus server bilan ulangandan keyin yoqiladi. Hozircha demo interfeys.');
});
