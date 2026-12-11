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
const home = document.getElementById('home');
const pages = {
  giveaway: document.getElementById('page-giveaway'),
  cases: document.getElementById('page-cases'),
  games: document.getElementById('page-games'),
  rewards: document.getElementById('page-rewards')
};
const dockItems = document.querySelectorAll('.dock-item');
function setActiveDock(page) {
  dockItems.forEach(item => {
    const active = item.dataset.page === page || (page === 'home' && item.dataset.dock === 'home');
    item.classList.toggle('active', active);
  });
}
function showPage(page) {
  const isHome = page === 'home';
  home.hidden = !isHome;
  Object.entries(pages).forEach(([key, element]) => {
    element.hidden = key !== page;
  });
  setActiveDock(page);
  window.scrollTo({top:0,behavior:'smooth'});
}
document.querySelectorAll('[data-page]').forEach(button => {
  button.addEventListener('click', () => showPage(button.dataset.page));
});
document.querySelectorAll('[data-dock="home"],[data-home]').forEach(control => {
  control.addEventListener('click', event => {
    if (control.tagName === 'A') event.preventDefault();
    showPage('home');
  });
});

const cardHolder = document.getElementById('card-holder');
if (cardHolder && user?.first_name) {
  cardHolder.textContent = (user.first_name + (user.last_name ? ' ' + user.last_name : '')).toUpperCase();
}
const cardNumber = document.getElementById('card-number');
const cardLast4 = new URLSearchParams(window.location.search).get('card_last4');
if (cardNumber && /^\\d{4}$/.test(cardLast4 || '')) {
  cardNumber.innerHTML = 'XXXX XXXX XXXX <b>' + cardLast4 + '</b>';
}
