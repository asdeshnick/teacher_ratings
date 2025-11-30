function setRating(stars, category) {
    const rating = parseInt(stars.getAttribute('data-rating'));
    const starContainer = stars.parentElement;

    // Update stars appearance
    starContainer.querySelectorAll('.star').forEach((star, index) => {
        if (index < rating) {
            star.classList.add('active');
        } else {
            star.classList.remove('active');
        }
    });

    // Update hidden input
    const hiddenInput = document.getElementById(category + '-rating');
    if (hiddenInput) {
        hiddenInput.value = rating;
    }
}

// Initialize star ratings
document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.star-rating').forEach(container => {
        const category = container.getAttribute('data-category');
        const hiddenInput = document.getElementById(category + '-rating');
        const currentRating = hiddenInput ? parseInt(hiddenInput.value) || 0 : 0;

        container.querySelectorAll('.star').forEach((star, index) => {
            if (index < currentRating) {
                star.classList.add('active');
            }

            star.addEventListener('click', function () {
                setRating(this, category);
            });
        });
    });

    // Confirmations for delete actions
    document.querySelectorAll('a[onclick]').forEach(link => {
        const originalOnclick = link.getAttribute('onclick');
        if (originalOnclick && originalOnclick.includes('confirm')) {
            link.addEventListener('click', function (e) {
                const message = originalOnclick.match(/confirm\('([^']+)'/)[1];
                if (!confirm(message)) {
                    e.preventDefault();
                }
            });
        }
    });
});

function setRating(stars, category) {
    const rating = parseInt(stars.getAttribute('data-rating'));
    const starContainer = stars.parentElement;

    // Update stars appearance
    starContainer.querySelectorAll('.star').forEach((star, index) => {
        if (index < rating) {
            star.classList.add('active');
        } else {
            star.classList.remove('active');
        }
    });

    // Update hidden input
    const hiddenInput = document.getElementById(category + '-rating');
    if (hiddenInput) {
        hiddenInput.value = rating;
    }
}

// Initialize star ratings
document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.star-rating').forEach(container => {
        const category = container.getAttribute('data-category');
        const hiddenInput = document.getElementById(category + '-rating');
        const currentRating = hiddenInput ? parseInt(hiddenInput.value) || 0 : 0;

        container.querySelectorAll('.star').forEach((star, index) => {
            if (index < currentRating) {
                star.classList.add('active');
            }

            star.addEventListener('click', function () {
                setRating(this, category);
            });
        });
    });

    // Confirmations for delete actions
    document.querySelectorAll('a[onclick]').forEach(link => {
        const originalOnclick = link.getAttribute('onclick');
        if (originalOnclick && originalOnclick.includes('confirm')) {
            link.addEventListener('click', function (e) {
                const message = originalOnclick.match(/confirm\('([^']+)'/)[1];
                if (!confirm(message)) {
                    e.preventDefault();
                }
            });
        }
    });

    document.querySelectorAll('.star').forEach(star => {
        star.addEventListener('click', function () {
            const form = this.closest('.rating-form');
            if (form && form.style.pointerEvents === 'none') {
                alert('Вы не можете оценить этого учителя сейчас. Пожалуйста, подождите 8 часов между оценками.');
            }
        });
    });
});
