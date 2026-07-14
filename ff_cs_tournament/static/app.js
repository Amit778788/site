gsap.registerPlugin(ScrollTrigger);

const loader = document.getElementById('loader');
const menuBtn = document.getElementById('menuBtn');
const navLinks = document.getElementById('navLinks');
const cursorGlow = document.getElementById('cursorGlow');
const particleLayer = document.getElementById('particleLayer');
const joinModal = document.getElementById('joinModal');
const closeModal = document.getElementById('closeModal');
const joinForm = document.getElementById('joinForm');
const selectedMode = document.getElementById('selectedMode');
const tournamentMode = document.getElementById('tournamentMode');
const toast = document.getElementById('toast');

window.addEventListener('load', () => {
  setTimeout(() => {
    loader.style.opacity = '0';
    loader.style.visibility = 'hidden';
  }, 900);
});

menuBtn?.addEventListener('click', () => {
  navLinks.classList.toggle('open');
});

document.querySelectorAll('.navlinks a').forEach(a => {
  a.addEventListener('click', () => navLinks.classList.remove('open'));
});

document.querySelectorAll('[data-mode]').forEach(btn => {
  btn.addEventListener('click', () => {
    const mode = btn.dataset.mode;
    selectedMode.textContent = `${mode} Join`;
    tournamentMode.value = mode;
    joinModal.classList.add('show');
  });
});

closeModal.addEventListener('click', () => joinModal.classList.remove('show'));
joinModal.addEventListener('click', (e) => {
  if (e.target === joinModal) joinModal.classList.remove('show');
});

joinForm.addEventListener('submit', (e) => {
  e.preventDefault();
  joinModal.classList.remove('show');
  toast.textContent = 'Payment page open karein. Join request saved.';
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 2400);
});

document.addEventListener('mousemove', (e) => {
  cursorGlow.style.left = e.clientX + 'px';
  cursorGlow.style.top = e.clientY + 'px';
});

for (let i = 0; i < 28; i++) {
  const p = document.createElement('span');
  p.style.position = 'absolute';
  p.style.left = Math.random() * 100 + 'vw';
  p.style.top = Math.random() * 100 + 'vh';
  p.style.width = '3px';
  p.style.height = '3px';
  p.style.borderRadius = '50%';
  p.style.background = i % 3 === 0 ? '#ff4d00' : i % 3 === 1 ? '#00d4ff' : '#a855f7';
  p.style.opacity = '0.65';
  particleLayer.appendChild(p);
}

gsap.from('.brand, .menu-btn', { y: -20, opacity: 0, duration: 0.8, stagger: 0.1 });
gsap.from('.live-badge, .hero-title, .hero-subtitle, .hero-stats, .hero-actions', {
  y: 30, opacity: 0, duration: 1, stagger: 0.12, delay: 0.15
});

gsap.utils.toArray('.mode-card, .winner-card, .rules-card, .contact-card').forEach((card) => {
  gsap.from(card, {
    scrollTrigger: { trigger: card, start: 'top 85%' },
    y: 40,
    opacity: 0,
    duration: 0.9,
    ease: 'power2.out'
  });
});

const liveCount = document.getElementById('liveCount');
let count = 128;
setInterval(() => {
  count += Math.random() > 0.5 ? 1 : 0;
  liveCount.textContent = count;
}, 3000);