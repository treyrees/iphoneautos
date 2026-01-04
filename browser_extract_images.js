// =============================================================================
// BROWSER IMAGE EXTRACTOR - Run this in your browser's Developer Console
// =============================================================================
//
// Instructions:
// 1. Open one of these URLs in your browser:
//    - https://x.com/JJBAmanga/status/1883617155016524103
//    - https://wakelet.com/wake/dtYMuU_qMhErwtiFhzZRP
//
// 2. Press F12 (or Cmd+Option+I on Mac) to open Developer Tools
// 3. Go to the "Console" tab
// 4. Paste this entire script and press Enter
// 5. Copy the output and save to urls.txt
// 6. Run: python download_images.py urls.txt
// =============================================================================

(function extractAllImages() {
    const images = new Set();

    // Find all img elements
    document.querySelectorAll('img').forEach(img => {
        const src = img.src || img.dataset.src || img.getAttribute('data-src');
        if (src && !src.includes('emoji') && !src.includes('avatar') && !src.includes('profile')) {
            // For Twitter/X, try to get the highest resolution
            let url = src;
            if (url.includes('pbs.twimg.com')) {
                // Remove any existing format params and add high-res
                url = url.split('?')[0] + '?format=jpg&name=4096x4096';
            }
            images.add(url);
        }
    });

    // Find background images
    document.querySelectorAll('*').forEach(el => {
        const style = window.getComputedStyle(el);
        const bg = style.backgroundImage;
        if (bg && bg !== 'none') {
            const match = bg.match(/url\(["']?(.+?)["']?\)/);
            if (match && match[1]) {
                images.add(match[1]);
            }
        }
    });

    // Find images in data attributes
    document.querySelectorAll('[data-image-url], [data-src], [data-original]').forEach(el => {
        const url = el.dataset.imageUrl || el.dataset.src || el.dataset.original;
        if (url) images.add(url);
    });

    // Find picture source elements
    document.querySelectorAll('source').forEach(source => {
        const srcset = source.srcset;
        if (srcset) {
            srcset.split(',').forEach(s => {
                const url = s.trim().split(' ')[0];
                if (url) images.add(url);
            });
        }
    });

    // Filter for actual images
    const imageUrls = Array.from(images).filter(url => {
        return url.match(/\.(jpg|jpeg|png|webp|gif)/i) ||
               url.includes('pbs.twimg.com') ||
               url.includes('wakelet') ||
               url.includes('media');
    });

    console.log('\n====== FOUND ' + imageUrls.length + ' IMAGES ======\n');
    console.log(imageUrls.join('\n'));
    console.log('\n====== COPY THE URLS ABOVE ======\n');

    // Also copy to clipboard
    const text = imageUrls.join('\n');
    navigator.clipboard.writeText(text).then(() => {
        console.log('URLs copied to clipboard!');
    }).catch(() => {
        console.log('Could not copy to clipboard. Please copy manually from above.');
    });

    return imageUrls;
})();

// =============================================================================
// For X/Twitter specifically, also try scrolling through all images first:
// =============================================================================
//
// If the page has multiple images in a gallery or thread, scroll through
// them all before running this script to ensure they're loaded.
//
// For the Wakelet page, scroll all the way down to load all items first.
// =============================================================================
