// Header scroll effect
const siteHeader = document.getElementById('siteHeader');
if (siteHeader) {
    window.addEventListener('scroll', () => {
        if (window.scrollY > 20) {
            siteHeader.classList.add('is-scrolled');
        } else {
            siteHeader.classList.remove('is-scrolled');
        }
    }, { passive: true });
}

// Mobile drawer toggle & responsive state management
const DESKTOP_BREAKPOINT = 900;
const mobileToggle = document.getElementById('mobileNavToggle');
const mobileDrawer = document.getElementById('mobileNavDrawer');

function closeMobileDrawer() {
    if (mobileDrawer && mobileDrawer.classList.contains('is-open')) {
        mobileDrawer.classList.remove('is-open');
    }
    if (mobileToggle) {
        mobileToggle.setAttribute('aria-expanded', 'false');
    }
}

window.closeMobileDrawer = closeMobileDrawer;

if (mobileToggle && mobileDrawer) {
    mobileToggle.addEventListener('click', function(e) {
        e.stopPropagation();
        const isOpen = mobileDrawer.classList.toggle('is-open');
        mobileToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });

    document.addEventListener('click', function(e) {
        if (!mobileDrawer.contains(e.target) && !mobileToggle.contains(e.target)) {
            closeMobileDrawer();
        }
    });

    const handleViewportChange = () => {
        if (window.innerWidth > DESKTOP_BREAKPOINT) {
            closeMobileDrawer();
        }
    };

    window.addEventListener('resize', handleViewportChange, { passive: true });

    const desktopMediaQuery = window.matchMedia(`(min-width: ${DESKTOP_BREAKPOINT + 1}px)`);
    if (typeof desktopMediaQuery.addEventListener === 'function') {
        desktopMediaQuery.addEventListener('change', (e) => {
            if (e.matches) {
                closeMobileDrawer();
            }
        });
    }
}
