/* Dashboard Interactions */
document.addEventListener('DOMContentLoaded', () => {
    // Fade in effect for cards
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.classList.add('animate-fade-in');
    });

    // Mobile sidebar toggle logic can go here
});
