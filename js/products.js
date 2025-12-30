// داده‌های محصولات (از فایل JSON کپی شده)
const products = [
  {
    "نام محصول": "قفل کمدی اثرانگشتی ALOCK مدل CF1",
    "قیمت (تومان)": 3500000.0,
    "وب‌سایت": "ALOCK",
    "لینک محصول": "https://www.alock.ir/Product/307/قفل-کمدی-اثرانگشتی-alock-مدل-cf1",
    "دسته‌بندی": "قفل دیجیتال و دستگیره هوشمندقفل اثر انگشتیقفل کمدی اثرانگشتی ALOCK مدل CF1 / قفل دیجیتال و دستگیره هوشمندقفل اثر انگشتیقفل کمدی اثرانگشتی ALOCK مدل CF1 / قفل دیجیتال و دستگیره هوشمندقفل اثر انگشتیقفل کمدی اثرانگشتی ALOCK مدل CF1 / قفل دیجیتال و دستگیره هوشمندقفل اثر انگشتیقفل کمدی اثرانگشتی ALOCK مدل CF1",
    "کد محصول": "",
    "وضعیت موجودی": "نامشخص",
    "رتبه": "",
    "تعداد تصاویر": 0,
    "وزن": "280 گرم",
    "متریال": "دستگیره",
    "رنگ": "بدنه کاملا مشکی می باشد",
    "مدل": "CF1",
    "برند": "های موجود در بازار که از بدنه و پنل پلاستیک استفاده میکنند ، بدنه این قفل اثرانگشتی کابینتی از فلز می باشد"
  },
  // ... سایر محصولات (بقیه محصولات به همین شکل)
];

// متغیرهای جهانی
let currentPage = 1;
const productsPerPage = 9;
let filteredProducts = [...products];

// نمایش محصولات در صفحه اصلی
function displayFeaturedProducts() {
    const featuredContainer = document.getElementById('featured-products-container');
    if (!featuredContainer) return;
    
    // انتخاب 6 محصول اول به عنوان محصولات ویژه
    const featuredProducts = products.slice(0, 6);
    
    featuredContainer.innerHTML = featuredProducts.map(product => `
        <div class="product-card">
            <div class="product-image">
                <img src="${getProductImage(product)}" alt="${product['نام محصول']}" 
                     onerror="this.src='images/products/placeholder.jpg'">
            </div>
            <div class="product-info">
                <h3 class="product-title">${product['نام محصول']}</h3>
                <div class="product-price">${formatPrice(product['قیمت (تومان)'])} تومان</div>
                <div class="product-meta">
                    <span>مدل: ${product['مدل'] || '---'}</span>
                    <span>رنگ: ${getFirstColor(product['رنگ'])}</span>
                </div>
                <div class="product-actions">
                    <button class="product-btn view-btn" onclick="viewProductDetails(${products.indexOf(product)})">مشاهده جزئیات</button>
                    <button class="product-btn buy-btn" onclick="buyProduct('${product['نام محصول']}')">خرید محصول</button>
                </div>
            </div>
        </div>
    `).join('');
}

// نمایش محصولات در صفحه محصولات
function displayProducts() {
    const productsContainer = document.getElementById('products-container');
    if (!productsContainer) return;
    
    // محاسبه محصولات برای صفحه جاری
    const startIndex = (currentPage - 1) * productsPerPage;
    const endIndex = startIndex + productsPerPage;
    const productsToShow = filteredProducts.slice(startIndex, endIndex);
    
    productsContainer.innerHTML = productsToShow.map(product => `
        <div class="product-card">
            <div class="product-image">
                <img src="${getProductImage(product)}" alt="${product['نام محصول']}"
                     onerror="this.src='images/products/placeholder.jpg'">
            </div>
            <div class="product-info">
                <h3 class="product-title">${product['نام محصول']}</h3>
                <div class="product-price">${formatPrice(product['قیمت (تومان)'])} تومان</div>
                <div class="product-meta">
                    <span>مدل: ${product['مدل'] || '---'}</span>
                    <span>وزن: ${product['وزن'] || '---'}</span>
                </div>
                <div class="product-actions">
                    <button class="product-btn view-btn" onclick="viewProductDetails(${products.indexOf(product)})">مشاهده جزئیات</button>
                    <button class="product-btn buy-btn" onclick="buyProduct('${product['نام محصول']}')">خرید محصول</button>
                </div>
            </div>
        </div>
    `).join('');
    
    // ایجاد صفحه‌بندی
    createPagination();
}

// ایجاد صفحه‌بندی
function createPagination() {
    const paginationContainer = document.getElementById('pagination');
    if (!paginationContainer) return;
    
    const totalPages = Math.ceil(filteredProducts.length / productsPerPage);
    
    let paginationHTML = '';
    
    // دکمه قبلی
    if (currentPage > 1) {
        paginationHTML += `<button onclick="changePage(${currentPage - 1})">قبلی</button>`;
    }
    
    // صفحات
    for (let i = 1; i <= totalPages; i++) {
        if (i === currentPage) {
            paginationHTML += `<button class="active" onclick="changePage(${i})">${i}</button>`;
        } else {
            paginationHTML += `<button onclick="changePage(${i})">${i}</button>`;
        }
    }
    
    // دکمه بعدی
    if (currentPage < totalPages) {
        paginationHTML += `<button onclick="changePage(${currentPage + 1})">بعدی</button>`;
    }
    
    paginationContainer.innerHTML = paginationHTML;
}

// تغییر صفحه
function changePage(page) {
    currentPage = page;
    displayProducts();
    window.scrollTo({top: 0, behavior: 'smooth'});
}

// نمایش جزئیات محصول در مودال
function viewProductDetails(productIndex) {
    const product = products[productIndex];
    const modal = document.getElementById('product-modal');
    const modalDetails = document.getElementById('modal-product-details');
    
    if (!product || !modal || !modalDetails) return;
    
    modalDetails.innerHTML = `
        <div class="modal-product-details">
            <div class="modal-product-image">
                <img src="${getProductImage(product)}" alt="${product['نام محصول']}"
                     onerror="this.src='images/products/placeholder.jpg'">
                <div class="product-status">وضعیت: ${product['وضعیت موجودی']}</div>
            </div>
            <div class="modal-product-info">
                <h2>${product['نام محصول']}</h2>
                <div class="modal-product-price">${formatPrice(product['قیمت (تومان)'])} تومان</div>
                <div class="modal-product-specs">
                    <div><span>برند:</span> <span>${product['برند'] ? extractBrandInfo(product['برند']) : 'ALOCK'}</span></div>
                    <div><span>مدل:</span> <span>${product['مدل'] || '---'}</span></div>
                    <div><span>رنگ:</span> <span>${product['رنگ'] || '---'}</span></div>
                    <div><span>جنس:</span> <span>${product['جنس'] || product['متریال'] || '---'}</span></div>
                    <div><span>وزن:</span> <span>${product['وزن'] || '---'}</span></div>
                    <div><span>دسته‌بندی:</span> <span>${extractCategory(product['دسته‌بندی'])}</span></div>
                </div>
                <p>${product['برند'] || 'محصولی با کیفیت از برند ALOCK'}</p>
                <div class="modal-product-actions">
                    <a href="${product['لینک محصول']}" target="_blank" class="btn-primary">مشاهده در سایت ALOCK</a>
                    <button class="btn-secondary" onclick="buyProduct('${product['نام محصول']}')">خرید محصول</button>
                </div>
            </div>
        </div>
    `;
    
    modal.style.display = 'block';
    
    // اضافه کردن رویداد برای بستن مودال
    const closeModal = document.querySelector('.close-modal');
    if (closeModal) {
        closeModal.onclick = function() {
            modal.style.display = 'none';
        };
    }
    
    // بستن مودال با کلیک خارج از آن
    window.onclick = function(event) {
        if (event.target == modal) {
            modal.style.display = 'none';
        }
    };
}

// خرید محصول
function buyProduct(productName) {
    alert(`محصول "${productName}" به سبد خرید اضافه شد.`);
    // در اینجا می‌توانید منطق اضافه کردن به سبد خرید را پیاده‌سازی کنید
}

// جستجوی محصولات
function setupSearch() {
    const searchInput = document.getElementById('search-input');
    const searchBtn = document.getElementById('search-btn');
    
    if (searchInput && searchBtn) {
        searchBtn.addEventListener('click', performSearch);
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                performSearch();
            }
        });
    }
}

// اجرای جستجو
function performSearch() {
    const searchInput = document.getElementById('search-input');
    const searchTerm = searchInput.value.trim().toLowerCase();
    
    if (searchTerm === '') {
        filteredProducts = [...products];
    } else {
        filteredProducts = products.filter(product => 
            product['نام محصول'].toLowerCase().includes(searchTerm) ||
            (product['مدل'] && product['مدل'].toLowerCase().includes(searchTerm)) ||
            (product['برند'] && product['برند'].toLowerCase().includes(searchTerm))
        );
    }
    
    currentPage = 1;
    displayProducts();
}

// فیلتر بر اساس قیمت
function setupPriceFilter() {
    const priceFilter = document.getElementById('price-filter');
    if (priceFilter) {
        priceFilter.addEventListener('change', function() {
            const value = this.value;
            
            if (value === 'asc') {
                filteredProducts.sort((a, b) => (a['قیمت (تومان)'] || 0) - (b['قیمت (تومان)'] || 0));
            } else if (value === 'desc') {
                filteredProducts.sort((a, b) => (b['قیمت (تومان)'] || 0) - (a['قیمت (تومان)'] || 0));
            } else {
                filteredProducts = [...products];
            }
            
            currentPage = 1;
            displayProducts();
        });
    }
}

// فیلتر بر اساس دسته‌بندی
function setupCategoryFilter() {
    const categoryFilter = document.getElementById('category-filter');
    if (categoryFilter) {
        categoryFilter.addEventListener('change', function() {
            const value = this.value;
            
            if (value === '') {
                filteredProducts = [...products];
            } else {
                filteredProducts = products.filter(product => 
                    product['دسته‌بندی'] && product['دسته‌بندی'].includes(value)
                );
            }
            
            currentPage = 1;
            displayProducts();
        });
    }
}

// تابع کمکی برای فرمت قیمت
function formatPrice(price) {
    if (!price) return '---';
    return price.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

// تابع کمکی برای استخراج رنگ اول از رشته رنگ
function getFirstColor(colorString) {
    if (!colorString) return '---';
    
    const colors = ['مشکی', 'طلایی', 'نقره‌ای', 'سفید', 'آبی', 'قرمز', 'سبز'];
    for (const color of colors) {
        if (colorString.includes(color)) {
            return color;
        }
    }
    
    return '---';
}

// تابع کمکی برای استخراج دسته‌بندی اصلی
function extractCategory(categoryString) {
    if (!categoryString) return '---';
    
    // حذف تکرارها و تقسیم بر اساس اسلش
    const parts = categoryString.split('/').map(part => part.trim());
    if (parts.length > 0) {
        return parts[0];
    }
    
    return '---';
}

// تابع کمکی برای استخراج اطلاعات برند
function extractBrandInfo(brandString) {
    if (!brandString) return 'ALOCK';
    
    if (brandString.includes('ALOCK')) {
        return 'ALOCK';
    }
    
    return 'ALOCK';
}

// مقداردهی اولیه هنگام لود صفحه
document.addEventListener('DOMContentLoaded', function() {
    displayFeaturedProducts();
    displayProducts();
    setupSearch();
    setupPriceFilter();
    setupCategoryFilter();
});


// تابع برای دریافت آدرس عکس محصول
function getProductImage(product) {
    const productName = product['نام محصول'];
    const model = product['مدل'];
    
    // محصول خاص CF1
    if (model === 'CF1') {
        return '/home/ghost/Desktop/smart-lock-scraper/images/CF1-1_477959994.jpg';
    }
    
    // سایر محصولات - در آینده می‌توانید آدرس‌های دیگر را اضافه کنید
    // الگوی پیش‌فرض
    return 'images/products/placeholder.jpg';
}