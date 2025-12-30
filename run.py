#!/usr/bin/env python3
"""
اسکرپر جامع برای استخراج کامل اطلاعات محصولات قفل هوشمند از سایت‌های ایرانی
"""

import requests
from bs4 import BeautifulSoup
import json
import re
import time
import random
from datetime import datetime
from urllib.parse import urljoin, urlparse
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Optional
import html

# تنظیمات لاگینگ
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# تنظیمات
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}

# تأخیر تصادفی برای جلوگیری از بلاک شدن
def random_delay(min_seconds=1, max_seconds=3):
    time.sleep(random.uniform(min_seconds, max_seconds))

def create_session():
    """ایجاد یک session با تنظیمات مناسب"""
    session = requests.Session()
    session.headers.update(HEADERS)
    return session

def clean_text(text: str) -> str:
    """پاکسازی متن از کاراکترهای اضافی"""
    if not text:
        return ""
    
    # حذف کاراکترهای خاص و نیم‌فاصله
    text = text.replace('\u200c', ' ').replace('\xa0', ' ').replace('\r', ' ').replace('\t', ' ')
    
    # حذف فضای خالی اضافی
    text = ' '.join(text.split())
    
    # حذف HTML entities
    text = html.unescape(text)
    
    return text.strip()

def extract_price(text: str) -> Optional[float]:
    """استخراج قیمت از متن با الگوهای مختلف"""
    text = clean_text(text)
    
    if not text:
        return None
    
    # الگوهای مختلف قیمت
    patterns = [
        r'([\d,]+)\s*تومان',
        r'تومان\s*([\d,]+)',
        r'قیمت:\s*([\d,]+)',
        r'قیمت\s*:\s*([\d,]+)',
        r'([\d,]+)\s*ریال',
        r'(\$\s*[\d,.]+)',  # دلار
        r'(\€\s*[\d,.]+)',  # یورو
        r'([\d,]+)\s*ت\.?و?م?ا?ن?',
        r'([\d.,]+)\s*[تت][وو][مم][اآ][نن]',
    ]
    
    for pattern in patterns:
        try:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # آخرین قیمت پیدا شده (معمولاً جدیدترین)
                price_str = str(matches[-1]).replace(',', '').replace('.', '').replace('$', '').replace('€', '').strip()
                if price_str:
                    return float(price_str)
        except:
            continue
    
    return None

def get_page_content(url: str, session: requests.Session) -> Optional[BeautifulSoup]:
    """دریافت محتوای صفحه با مدیریت خطا"""
    try:
        logger.info(f"در حال دریافت: {url}")
        response = session.get(url, timeout=30)
        response.raise_for_status()
        
        # بررسی کد وضعیت
        if response.status_code != 200:
            logger.warning(f"کد وضعیت غیرمعمول: {response.status_code} برای {url}")
            return None
        
        # بررسی نوع محتوا
        content_type = response.headers.get('content-type', '')
        if 'text/html' not in content_type:
            logger.warning(f"محتوا HTML نیست: {content_type} برای {url}")
            return None
        
        # بررسی حجم محتوا
        if len(response.content) < 100:
            logger.warning(f"محتوای بسیار کم برای {url}")
            return None
        
        soup = BeautifulSoup(response.content, 'html.parser', from_encoding='utf-8')
        return soup
        
    except requests.exceptions.Timeout:
        logger.error(f"Timeout برای {url}")
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP error برای {url}: {e}")
    except requests.exceptions.RequestException as e:
        logger.error(f"خطا در دریافت {url}: {e}")
    except Exception as e:
        logger.error(f"خطای غیرمنتظره برای {url}: {e}")
    
    return None

def extract_specifications_from_table(soup: BeautifulSoup) -> Dict[str, str]:
    """استخراج مشخصات از جداول"""
    specs = {}
    
    # پیدا کردن تمام جدول‌ها
    tables = soup.find_all('table')
    
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) >= 2:
                key = clean_text(cells[0].get_text())
                value = clean_text(cells[1].get_text())
                
                if key and value:
                    specs[key] = value
    
    return specs

def extract_specifications_from_lists(soup: BeautifulSoup) -> Dict[str, str]:
    """استخراج مشخصات از لیست‌ها"""
    specs = {}
    
    # لیست‌های HTML
    list_selectors = ['ul', 'ol', 'dl']
    
    for selector in list_selectors:
        lists = soup.find_all(selector)
        for lst in lists:
            if selector == 'dl':  # definition list
                dt_elements = lst.find_all('dt')
                dd_elements = lst.find_all('dd')
                
                for dt, dd in zip(dt_elements, dd_elements):
                    key = clean_text(dt.get_text())
                    value = clean_text(dd.get_text())
                    
                    if key and value:
                        specs[key] = value
            else:  # ul یا ol
                items = lst.find_all('li')
                for item in items:
                    text = clean_text(item.get_text())
                    if ':' in text:
                        parts = text.split(':', 1)
                        key = parts[0].strip()
                        value = parts[1].strip()
                        
                        if key and value:
                            specs[key] = value
                    elif text:
                        # اگر فقط یک مقدار است
                        specs[f"ویژگی {len(specs)+1}"] = text
    
    return specs

def extract_specifications_from_divs(soup: BeautifulSoup) -> Dict[str, str]:
    """استخراج مشخصات از divها با کلاس‌های مشخص"""
    specs = {}
    
    # کلاس‌های رایج برای مشخصات
    spec_classes = [
        'specification', 'spec', 'feature', 'property',
        'attribute', 'detail', 'characteristic', 'tech-spec',
        'مشخصات', 'ویژگی', 'خصوصیات', 'اطلاعات'
    ]
    
    for class_name in spec_classes:
        divs = soup.find_all('div', class_=re.compile(class_name, re.I))
        
        for div in divs:
            # جستجوی درون div برای عناصر مشخصات
            paragraphs = div.find_all(['p', 'span', 'div'])
            for p in paragraphs:
                text = clean_text(p.get_text())
                if ':' in text:
                    parts = text.split(':', 1)
                    key = parts[0].strip()
                    value = parts[1].strip()
                    
                    if key and value:
                        specs[key] = value
    
    return specs

def extract_all_specifications(soup: BeautifulSoup) -> Dict[str, Any]:
    """استخراج تمام مشخصات از صفحه"""
    all_specs = {}
    
    # استخراج از جدول‌ها
    table_specs = extract_specifications_from_table(soup)
    all_specs.update(table_specs)
    
    # استخراج از لیست‌ها
    list_specs = extract_specifications_from_lists(soup)
    all_specs.update(list_specs)
    
    # استخراج از divها
    div_specs = extract_specifications_from_divs(soup)
    all_specs.update(div_specs)
    
    # جستجوی الگوهای متنی رایج
    text = soup.get_text()
    patterns = {
        'وزن': r'وزن[:\s]*([\d.,]+)\s*(کیلوگرم|گرم|kg|g|کیلو)',
        'ابعاد': r'ابعاد[:\s]*([\d.,\s×x*]+)\s*(سانتی‌متر|میلی‌متر|cm|mm|متر)',
        'جنس': r'جنس[:\s]*([^\n\r.]+)',
        'متریال': r'متریال[:\s]*([^\n\r.]+)',
        'رنگ': r'رنگ[:\s]*([^\n\r.]+)',
        'سایز': r'سایز[:\s]*([^\n\r.]+)',
        'مدل': r'مدل[:\s]*([^\n\r.]+)',
        'برند': r'برند[:\s]*([^\n\r.]+)',
        'کشور سازنده': r'کشور\s*سازنده[:\s]*([^\n\r.]+)',
        'گارانتی': r'گارانتی[:\s]*([^\n\r.]+)',
        'ضد آب': r'ضد\s*آب[:\s]*([^\n\r.]+)',
        'باتری': r'باتری[:\s]*([^\n\r.]+)',
        'ولتاژ': r'ولتاژ[:\s]*([\d.,]+)\s*(ولت|v)',
        'جریان': r'جریان[:\s]*([\d.,]+)\s*(آمپر|a)',
    }
    
    for key, pattern in patterns.items():
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            if isinstance(matches[0], tuple):
                value = ' '.join(matches[0])
            else:
                value = matches[0]
            
            value = clean_text(str(value))
            if value:
                all_specs[key] = value
    
    return all_specs

def extract_product_details(soup: BeautifulSoup, url: str) -> Dict[str, Any]:
    """استخراج جزئیات کامل محصول از صفحه"""
    details = {}
    
    # استخراج عنوان اصلی
    title_selectors = ['h1.product-title', 'h1.title', 'h1.entry-title', 
                      'h1', '.product_title', '.product-name', '.title-page']
    
    for selector in title_selectors:
        title_elem = soup.select_one(selector)
        if title_elem:
            details['title'] = clean_text(title_elem.get_text())
            break
    
    if 'title' not in details:
        # جستجوی عنوان در تگ title
        title_tag = soup.find('title')
        if title_tag:
            details['title'] = clean_text(title_tag.get_text())
    
    # استخراج قیمت
    price_selectors = ['.price', '.woocommerce-Price-amount', '.product-price',
                      '.amount', '.price-box', '.product-price-box',
                      '[class*="price"]', '[id*="price"]']
    
    for selector in price_selectors:
        price_elements = soup.select(selector)
        for elem in price_elements:
            price_text = clean_text(elem.get_text())
            price = extract_price(price_text)
            if price:
                details['price'] = price
                break
        if 'price' in details:
            break
    
    # استخراج توضیحات کامل
    description_selectors = ['.product-description', '.description', 
                           '.woocommerce-product-details__short-description',
                           '.entry-content', '.product-details',
                           '#tab-description', '.tab-content',
                           '.product_content', '.product-info']
    
    descriptions = []
    for selector in description_selectors:
        desc_elements = soup.select(selector)
        for elem in desc_elements:
            desc_text = clean_text(elem.get_text())
            if desc_text and len(desc_text) > 20:
                descriptions.append(desc_text)
    
    if descriptions:
        details['description'] = ' '.join(descriptions[:3])  # حداکثر ۳ بخش اول
    
    # استخراج تصاویر
    image_selectors = ['.product-image img', '.woocommerce-product-gallery__image img',
                      '.product-img img', 'img.wp-post-image', '.main-image img',
                      '[class*="image"] img', '#main-image img', '.gallery img']
    
    images = []
    for selector in image_selectors:
        img_elements = soup.select(selector)
        for img in img_elements:
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            if src:
                img_url = urljoin(url, src)
                images.append(img_url)
    
    if images:
        details['images'] = images[:5]  # حداکثر ۵ تصویر
    
    # استخراج مشخصات فنی کامل
    specs = extract_all_specifications(soup)
    if specs:
        details['specifications'] = specs
    
    # استخراج دسته‌بندی‌ها
    categories = []
    category_selectors = ['.breadcrumb', '.product-category', '.category',
                         '.breadcrumbs', '[class*="breadcrumb"]', '[class*="category"]']
    
    for selector in category_selectors:
        cat_elements = soup.select(selector)
        for elem in cat_elements:
            cat_text = clean_text(elem.get_text())
            if cat_text:
                # جدا کردن دسته‌ها بر اساس جداکننده‌ها
                parts = re.split(r'›|>|»|/|\|', cat_text)
                for part in parts:
                    part_clean = clean_text(part)
                    if part_clean and len(part_clean) > 2 and part_clean.lower() not in ['خانه', 'home', 'اصلی', 'main']:
                        categories.append(part_clean)
    
    if categories:
        details['categories'] = categories
    
    # استخراج SKU یا کد محصول
    sku_patterns = [r'کد\s*محصول[:\s]*([^\s]+)', r'SKU[:\s]*([^\s]+)', 
                   r'شناسه\s*محصول[:\s]*([^\s]+)', r'کد[:\s]*([^\s]+)']
    
    for pattern in sku_patterns:
        matches = re.findall(pattern, soup.get_text(), re.IGNORECASE)
        if matches:
            details['sku'] = clean_text(matches[0])
            break
    
    # استخراج وضعیت موجودی
    stock_selectors = ['.stock', '.availability', '.in-stock', '.out-of-stock',
                      '[class*="stock"]', '[class*="availability"]']
    
    for selector in stock_selectors:
        stock_elem = soup.select_one(selector)
        if stock_elem:
            stock_text = clean_text(stock_elem.get_text())
            if stock_text:
                details['stock_status'] = stock_text
                break
    
    # استخراج رتبه‌بندی و نظرات
    rating_selectors = ['.rating', '.product-rating', '.star-rating',
                       '[class*="rating"]', '[class*="review"]']
    
    for selector in rating_selectors:
        rating_elem = soup.select_one(selector)
        if rating_elem:
            rating_text = clean_text(rating_elem.get_text())
            # استخراج عدد رتبه
            rating_match = re.search(r'([\d.]+)\s*از\s*5|([\d.]+)/5|(\d+)\s*ستاره', rating_text)
            if rating_match:
                for group in rating_match.groups():
                    if group:
                        details['rating'] = float(group)
                        break
            else:
                details['rating_text'] = rating_text
    
    return details

def scrape_jahansmart() -> List[Dict[str, Any]]:
    """استخراج کامل از جهان اسمارت"""
    logger.info("شروع استخراج کامل از جهان اسمارت")
    products = []
    session = create_session()
    
    base_url = "https://jahansmart.com/p-category/smart-lock/"
    soup = get_page_content(base_url, session)
    
    if not soup:
        return products
    
    # پیدا کردن لینک‌های محصول
    product_links = set()
    
    # جستجوی لینک‌های محصول در المنت‌های مختلف
    link_selectors = [
        'a[href*="/product/"]',
        'a[href*="/shop/"]',
        '.product a[href]',
        '.product-item a[href]',
        '.woocommerce-loop-product__link',
        'a.add_to_cart_button'
    ]
    
    for selector in link_selectors:
        links = soup.select(selector)
        for link in links:
            href = link.get('href')
            if href and '/product/' in href:
                full_url = urljoin(base_url, href)
                product_links.add(full_url)
    
    # همچنین جستجوی المنت‌هایی که حاوی لینک محصول هستند
    product_elements = soup.select('.product, .product-item, .shop-item, li.product')
    for element in product_elements:
        link = element.find('a', href=True)
        if link and '/product/' in link['href']:
            full_url = urljoin(base_url, link['href'])
            product_links.add(full_url)
    
    logger.info(f"تعداد لینک‌های محصول یافت شده در جهان اسمارت: {len(product_links)}")
    
    for idx, product_url in enumerate(list(product_links)[:30]):  # حداکثر ۳۰ محصول
        try:
            random_delay(1, 2)
            logger.info(f"  پردازش محصول {idx+1}/{len(product_links)}: {product_url}")
            
            product_soup = get_page_content(product_url, session)
            if not product_soup:
                continue
            
            # استخراج اطلاعات کامل از صفحه محصول
            details = extract_product_details(product_soup, product_url)
            
            # اگر عنوان محصول وجود ندارد، از URL استخراج کن
            if 'title' not in details or not details['title']:
                # استخراج نام از URL
                url_parts = product_url.split('/')
                for part in reversed(url_parts):
                    if part and '-' in part:
                        title = ' '.join(part.split('-')).title()
                        details['title'] = title
                        break
            
            # ایجاد شیء محصول کامل
            product = {
                'website': 'جهان اسمارت',
                'website_url': base_url,
                'product_url': product_url,
                'scraped_at': datetime.now().isoformat(),
                **details
            }
            
            products.append(product)
            logger.info(f"    ✓ استخراج شد: {product.get('title', 'بدون عنوان')[:50]}")
            
        except Exception as e:
            logger.error(f"خطا در پردازش محصول جهان اسمارت {idx}: {e}")
            continue
    
    logger.info(f"تعداد محصولات استخراج شده از جهان اسمارت: {len(products)}")
    return products

def scrape_acogroup() -> List[Dict[str, Any]]:
    """استخراج کامل از ACO Group"""
    logger.info("شروع استخراج کامل از ACO Group")
    products = []
    session = create_session()
    
    base_url = "https://acogroup.ir/product-category/%D9%82%D9%81%D9%84-%D9%88-%DA%86%D8%B4%D9%85%DB%8C-%D8%AF%DB%8C%D8%AC%DB%8C%D8%AA%D8%A7%D9%84/"
    soup = get_page_content(base_url, session)
    
    if not soup:
        return products
    
    # پیدا کردن لینک‌های محصول در سایت ACO Group
    product_links = set()
    
    # ACO Group احتمالاً از ووکامرس استفاده می‌کند
    woocommerce_selectors = [
        'li.product a.woocommerce-LoopProduct-link',
        '.product a[href*="/product/"]',
        '.product-item a[href]',
        'a.add_to_cart_button',
        '.woocommerce-loop-product__link'
    ]
    
    for selector in woocommerce_selectors:
        links = soup.select(selector)
        for link in links:
            href = link.get('href')
            if href:
                full_url = urljoin(base_url, href)
                product_links.add(full_url)
    
    # جستجوی عمومی
    all_links = soup.find_all('a', href=re.compile(r'/product/'))
    for link in all_links:
        href = link.get('href')
        if href:
            full_url = urljoin(base_url, href)
            product_links.add(full_url)
    
    logger.info(f"تعداد لینک‌های محصول یافت شده در ACO Group: {len(product_links)}")
    
    for idx, product_url in enumerate(list(product_links)[:30]):
        try:
            random_delay(1, 2)
            logger.info(f"  پردازش محصول {idx+1}/{len(product_links)}: {product_url}")
            
            product_soup = get_page_content(product_url, session)
            if not product_soup:
                continue
            
            # استخراج اطلاعات کامل از صفحه محصول
            details = extract_product_details(product_soup, product_url)
            
            # ایجاد شیء محصول کامل
            product = {
                'website': 'ACO Group',
                'website_url': base_url,
                'product_url': product_url,
                'scraped_at': datetime.now().isoformat(),
                **details
            }
            
            products.append(product)
            logger.info(f"    ✓ استخراج شد: {product.get('title', 'بدون عنوان')[:50]}")
            
        except Exception as e:
            logger.error(f"خطا در پردازش محصول ACO Group {idx}: {e}")
            continue
    
    logger.info(f"تعداد محصولات استخراج شده از ACO Group: {len(products)}")
    return products

def scrape_alock() -> List[Dict[str, Any]]:
    """استخراج کامل از ALOCK"""
    logger.info("شروع استخراج کامل از ALOCK")
    products = []
    session = create_session()
    
    base_url = "https://www.alock.ir/Products/1/%D9%82%D9%81%D9%84-%D8%AF%DB%8C%D8%AC%DB%8C%D8%AA%D8%A7%D9%84-%D9%88-%D8%AF%D8%B3%D8%AA%DA%AF%DB%8C%D8%B1%D9%87-%D9%87%D9%88%D8%B4%D9%85%D9%86%D8%AF/"
    soup = get_page_content(base_url, session)
    
    if not soup:
        return products
    
    # پیدا کردن لینک‌های محصول در سایت ALOCK
    product_links = set()
    
    # ALOCK ممکن است ساختار متفاوتی داشته باشد
    link_patterns = [
        r'/product/',
        r'/products/',
        r'/محصول/',
        r'/%D9%85%D8%AD%D8%B5%D9%88%D9%84/'
    ]
    
    for pattern in link_patterns:
        links = soup.find_all('a', href=re.compile(pattern, re.I))
        for link in links:
            href = link.get('href')
            if href and not href.startswith('javascript'):
                full_url = urljoin(base_url, href)
                product_links.add(full_url)
    
    # همچنین جستجوی در المنت‌هایی که حاوی کلمات کلیدی هستند
    keyword_elements = soup.find_all(text=re.compile(r'قفل|آلاک|alock|محصول|خرید', re.I))
    for element in keyword_elements:
        parent = element.find_parent('a')
        if parent and parent.get('href'):
            href = parent.get('href')
            if href and not href.startswith('#'):
                full_url = urljoin(base_url, href)
                if 'alock.ir' in full_url:
                    product_links.add(full_url)
    
    logger.info(f"تعداد لینک‌های محصول یافت شده در ALOCK: {len(product_links)}")
    
    for idx, product_url in enumerate(list(product_links)[:30]):
        try:
            random_delay(1, 2)
            logger.info(f"  پردازش محصول {idx+1}/{len(product_links)}: {product_url}")
            
            # بررسی اینکه آیا این URL یک صفحه محصول است
            if not any(pattern in product_url.lower() for pattern in ['product', 'محصول', 'قفل', 'alock']):
                continue
            
            product_soup = get_page_content(product_url, session)
            if not product_soup:
                continue
            
            # استخراج اطلاعات کامل از صفحه محصول
            details = extract_product_details(product_soup, product_url)
            
            # ایجاد شیء محصول کامل
            product = {
                'website': 'ALOCK',
                'website_url': base_url,
                'product_url': product_url,
                'scraped_at': datetime.now().isoformat(),
                **details
            }
            
            products.append(product)
            logger.info(f"    ✓ استخراج شد: {product.get('title', 'بدون عنوان')[:50]}")
            
        except Exception as e:
            logger.error(f"خطا در پردازش محصول ALOCK {idx}: {e}")
            continue
    
    logger.info(f"تعداد محصولات استخراج شده از ALOCK: {len(products)}")
    return products

def scrape_all_sites() -> List[Dict[str, Any]]:
    """استخراج از تمام سایت‌ها به صورت موازی"""
    all_products = []
    
    # لیست توابع اسکرپ
    scraper_functions = [
        scrape_jahansmart,
        scrape_acogroup,
        scrape_alock
    ]
    
    # اجرای موازی
    with ThreadPoolExecutor(max_workers=3) as executor:
        future_to_scraper = {executor.submit(scraper): scraper.__name__ for scraper in scraper_functions}
        
        for future in as_completed(future_to_scraper):
            scraper_name = future_to_scraper[future]
            try:
                products = future.result()
                all_products.extend(products)
                logger.info(f"✅ {scraper_name}: {len(products)} محصول استخراج شد")
            except Exception as e:
                logger.error(f"❌ خطا در {scraper_name}: {e}")
    
    return all_products

def save_results(products: List[Dict[str, Any]]):
    """ذخیره نتایج در فرمت‌های مختلف"""
    if not products:
        logger.warning("هیچ محصولی برای ذخیره یافت نشد")
        return
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 1. ذخیره در JSON کامل
    filename = f"products_complete_{timestamp}.json"
    
    # مرتب‌سازی محصولات بر اساس وب‌سایت و قیمت
    def get_sort_key(product):
        # اول بر اساس وب‌سایت
        site_order = {'جهان اسمارت': 1, 'ACO Group': 2, 'ALOCK': 3}
        site = product.get('website', '')
        site_score = site_order.get(site, 99)
        
        # سپس بر اساس قیمت (محصولات بدون قیمت در انتها)
        price = product.get('price')
        price_score = float('inf') if price is None else price
        
        return (site_score, price_score)
    
    sorted_products = sorted(products, key=get_sort_key)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(sorted_products, f, ensure_ascii=False, indent=2, default=str)
    
    logger.info(f"📄 نتایج کامل در {filename} ذخیره شد")
    
    # 2. ذخیره نسخه ساده‌تر (برای Excel)
    simple_filename = f"products_summary_{timestamp}.json"
    simple_data = []
    
    for product in sorted_products:
        simple_product = {
            'نام محصول': product.get('title', 'نامشخص'),
            'قیمت (تومان)': product.get('price'),
            'وب‌سایت': product.get('website', 'نامشخص'),
            'لینک محصول': product.get('product_url', ''),
            'دسته‌بندی': ' / '.join(product.get('categories', [])),
            'کد محصول': product.get('sku', ''),
            'وضعیت موجودی': product.get('stock_status', 'نامشخص'),
            'رتبه': product.get('rating', ''),
            'تعداد تصاویر': len(product.get('images', [])),
        }
        
        # اضافه کردن مهمترین مشخصات
        specs = product.get('specifications', {})
        for key in ['وزن', 'ابعاد', 'جنس', 'متریال', 'رنگ', 'مدل', 'برند']:
            if key in specs:
                simple_product[key] = specs[key]
        
        simple_data.append(simple_product)
    
    with open(simple_filename, 'w', encoding='utf-8') as f:
        json.dump(simple_data, f, ensure_ascii=False, indent=2)
    
    logger.info(f"📄 نتایج خلاصه در {simple_filename} ذخیره شد")
    
    # 3. ذخیره گزارش متنی
    txt_filename = f"products_report_{timestamp}.txt"
    with open(txt_filename, 'w', encoding='utf-8') as f:
        f.write("=" * 100 + "\n")
        f.write(f"گزارش کامل استخراج محصولات قفل هوشمند\n")
        f.write(f"تاریخ: {datetime.now().strftime('%Y/%m/%d %H:%M:%S')}\n")
        f.write(f"تعداد کل محصولات: {len(products)}\n")
        f.write("=" * 100 + "\n\n")
        
        # گروه‌بندی بر اساس وب‌سایت
        sites = {}
        for product in products:
            site = product.get('website', 'نامشخص')
            if site not in sites:
                sites[site] = []
            sites[site].append(product)
        
        for site, site_products in sites.items():
            f.write(f"\n{'='*80}\n")
            f.write(f"وب‌سایت: {site} - تعداد محصولات: {len(site_products)}\n")
            f.write(f"{'='*80}\n\n")
            
            for i, product in enumerate(site_products, 1):
                f.write(f"محصول #{i}\n")
                f.write(f"{'-'*40}\n")
                
                title = product.get('title', 'بدون عنوان')
                f.write(f"عنوان: {title}\n")
                
                price = product.get('price')
                if price:
                    f.write(f"قیمت: {price:,.0f} تومان\n")
                else:
                    f.write(f"قیمت: نامشخص\n")
                
                if product.get('sku'):
                    f.write(f"کد محصول: {product.get('sku')}\n")
                
                if product.get('categories'):
                    f.write(f"دسته‌بندی: {' → '.join(product.get('categories', []))}\n")
                
                # نمایش مهمترین مشخصات
                specs = product.get('specifications', {})
                if specs:
                    f.write(f"\nمشخصات فنی:\n")
                    
                    important_keys = ['وزن', 'ابعاد', 'جنس', 'متریال', 'رنگ', 'مدل', 'برند', 
                                     'کشور سازنده', 'گارانتی', 'ضد آب', 'باتری', 'ولتاژ']
                    
                    for key in important_keys:
                        if key in specs:
                            f.write(f"  • {key}: {specs[key]}\n")
                    
                    # نمایش سایر مشخصات (حداکثر ۵ مورد)
                    other_keys = [k for k in specs.keys() if k not in important_keys]
                    for key in other_keys[:5]:
                        f.write(f"  • {key}: {specs[key]}\n")
                    
                    if len(other_keys) > 5:
                        f.write(f"  • و {len(other_keys) - 5} مشخصه دیگر...\n")
                
                if product.get('description'):
                    desc = product['description']
                    if len(desc) > 200:
                        desc = desc[:200] + "..."
                    f.write(f"\nتوضیحات: {desc}\n")
                
                if product.get('images'):
                    f.write(f"\nتصاویر: {len(product['images'])} تصویر موجود\n")
                
                f.write(f"لینک: {product.get('product_url', '')}\n")
                f.write(f"{'='*80}\n\n")
    
    logger.info(f"📝 گزارش متنی در {txt_filename} ذخیره شد")
    
    # 4. ذخیره مشخصات فنی به صورت جداگانه (CSV-like)
    specs_filename = f"specifications_{timestamp}.txt"
    with open(specs_filename, 'w', encoding='utf-8') as f:
        f.write("جدول مشخصات فنی محصولات\n")
        f.write("="*80 + "\n\n")
        
        for product in products:
            title = product.get('title', 'نامشخص')
            website = product.get('website', 'نامشخص')
            
            f.write(f"\nمحصول: {title}\n")
            f.write(f"وب‌سایت: {website}\n")
            f.write("-"*40 + "\n")
            
            specs = product.get('specifications', {})
            if specs:
                for key, value in specs.items():
                    f.write(f"{key}: {value}\n")
            else:
                f.write("مشخصات فنی موجود نیست\n")
            
            f.write("\n")
    
    logger.info(f"📋 جدول مشخصات فنی در {specs_filename} ذخیره شد")

def display_summary(products: List[Dict[str, Any]]):
    """نمایش خلاصه نتایج"""
    if not products:
        print("\n⚠️ هیچ محصولی یافت نشد.")
        return
    
    print("\n" + "="*100)
    print("📊 گزارش جامع نتایج استخراج")
    print("="*100)
    
    # گروه‌بندی بر اساس وب‌سایت
    sites = {}
    for product in products:
        site = product.get('website', 'نامشخص')
        if site not in sites:
            sites[site] = []
        sites[site].append(product)
    
    for site, site_products in sites.items():
        print(f"\n🌐 {site}: {len(site_products)} محصول")
        
        # آمار قیمت
        priced_products = [p for p in site_products if p.get('price') is not None]
        unpriced_products = [p for p in site_products if p.get('price') is None]
        
        if priced_products:
            prices = [p['price'] for p in priced_products]
            avg_price = sum(prices) / len(prices)
            min_price = min(prices)
            max_price = max(prices)
            
            print(f"   💰 قیمت‌ها:")
            print(f"      • تعداد با قیمت: {len(priced_products)}")
            print(f"      • میانگین: {avg_price:,.0f} تومان")
            print(f"      • محدوده: {min_price:,.0f} تا {max_price:,.0f} تومان")
        
        if unpriced_products:
            print(f"   ❓ بدون قیمت: {len(unpriced_products)} محصول")
        
        # آمار مشخصات فنی
        products_with_specs = [p for p in site_products if p.get('specifications')]
        if products_with_specs:
            avg_specs = sum(len(p['specifications']) for p in products_with_specs) / len(products_with_specs)
            print(f"   📋 مشخصات فنی:")
            print(f"      • محصولات با مشخصات: {len(products_with_specs)}")
            print(f"      • میانگین تعداد مشخصات: {avg_specs:.1f}")
        
        # آمار تصاویر
        products_with_images = [p for p in site_products if p.get('images')]
        if products_with_images:
            total_images = sum(len(p['images']) for p in products_with_images)
            print(f"   🖼️  تصاویر: {total_images} تصویر در {len(products_with_images)} محصول")
    
    # آمار کلی
    total_products = len(products)
    total_with_price = sum(1 for p in products if p.get('price') is not None)
    total_with_specs = sum(1 for p in products if p.get('specifications'))
    total_with_images = sum(1 for p in products if p.get('images'))
    total_images = sum(len(p.get('images', [])) for p in products)
    
    # تعداد مشخصات منحصر به فرد
    all_spec_keys = set()
    for product in products:
        specs = product.get('specifications', {})
        all_spec_keys.update(specs.keys())
    
    print("\n" + "-"*100)
    print("📈 آمار کلی:")
    print(f"   📦 تعداد کل محصولات: {total_products}")
    print(f"   💵 محصولات با قیمت: {total_with_price} ({total_with_price/total_products*100:.1f}%)")
    print(f"   📋 محصولات با مشخصات فنی: {total_with_specs} ({total_with_specs/total_products*100:.1f}%)")
    print(f"   🖼️  محصولات با تصویر: {total_with_images} ({total_with_images/total_products*100:.1f}%)")
    print(f"   🖼️  تعداد کل تصاویر: {total_images}")
    print(f"   🔑 تعداد کل مشخصه‌های فنی منحصر به فرد: {len(all_spec_keys)}")
    print(f"   📅 تاریخ استخراج: {datetime.now().strftime('%Y/%m/%d %H:%M:%S')}")
    print("="*100)

def main():
    """تابع اصلی"""
    print("\n" + "="*100)
    print("🔐 اسکرپر جامع قفل‌های هوشمند")
    print("="*100)
    print("🎯 هدف: استخراج کامل تمام اطلاعات محصولات شامل:")
    print("   • مشخصات فنی کامل (وزن، ابعاد، جنس، متریال، رنگ، etc.)")
    print("   • قیمت و اطلاعات مالی")
    print("   • تصاویر محصول")
    print("   • توضیحات کامل")
    print("   • دسته‌بندی‌ها")
    print("   • وضعیت موجودی")
    print("   • و هر اطلاعات دیگر موجود در سایت")
    print("="*100)
    print("\nسایت‌های مورد بررسی:")
    print("  1. جهان اسمارت (jahansmart.com)")
    print("  2. ACO Group (acogroup.ir)")
    print("  3. ALOCK (alock.ir)")
    print("="*100 + "\n")
    
    logger.info("شروع فرآیند استخراج جامع")
    
    # استخراج از تمام سایت‌ها
    all_products = scrape_all_sites()
    
    if all_products:
        # ذخیره نتایج
        save_results(all_products)
        
        # نمایش خلاصه
        display_summary(all_products)
        
        # نمایش نمونه‌ای از محصولات با جزئیات کامل
        print("\n🎯 نمونه‌ای از محصولات استخراج شده با جزئیات کامل:\n")
        
        # پیدا کردن محصولات با بیشترین اطلاعات
        products_with_details = []
        for product in all_products:
            score = 0
            if product.get('price'): score += 1
            if product.get('specifications'): score += 2
            if product.get('images'): score += 1
            if product.get('description'): score += 1
            
            products_with_details.append((score, product))
        
        # مرتب‌سازی بر اساس امتیاز
        products_with_details.sort(reverse=True, key=lambda x: x[0])
        
        # نمایش ۳ محصول برتر
        for i, (score, product) in enumerate(products_with_details[:3], 1):
            title = product.get('title', 'بدون عنوان')
            website = product.get('website', 'نامشخص')
            price = product.get('price')
            specs = product.get('specifications', {})
            
            print(f"{i}. {title}")
            print(f"   🌐 {website}")
            
            if price:
                print(f"   💰 قیمت: {price:,.0f} تومان")
            
            # نمایش مهمترین مشخصات
            important_specs = []
            for key in ['وزن', 'ابعاد', 'جنس', 'متریال', 'رنگ', 'مدل']:
                if key in specs:
                    important_specs.append(f"{key}: {specs[key]}")
            
            if important_specs:
                print(f"   📋 {' | '.join(important_specs)}")
            
            # تعداد کل مشخصات
            if specs:
                print(f"   🔑 تعداد مشخصات فنی: {len(specs)} مورد")
            
            # تعداد تصاویر
            if product.get('images'):
                print(f"   🖼️  تعداد تصاویر: {len(product['images'])}")
            
            print()
        
        print(f"\n✅ استخراج کامل شد! {len(all_products)} محصول با جزئیات کامل استخراج شد.")
        print("\n📁 فایل‌های ایجاد شده:")
        print("   - products_complete_YYYYMMDD_HHMMSS.json (داده‌های کامل با تمام جزئیات)")
        print("   - products_summary_YYYYMMDD_HHMMSS.json (خلاصه برای Excel)")
        print("   - products_report_YYYYMMDD_HHMMSS.txt (گزارش متنی کامل)")
        print("   - specifications_YYYYMMDD_HHMMSS.txt (جدول مشخصات فنی)")
        print("   - scraper.log (لاگ اجرا)")
        
    else:
        print("\n⚠️ هیچ محصولی یافت نشد.")
        print("   دلایل احتمالی:")
        print("   - سایت‌ها ممکن است ساختار خود را تغییر داده باشند")
        print("   - ممکن است دسترسی محدود باشد")
        print("   - اتصال اینترنت را بررسی کنید")
        print("   - ممکن است نیاز به استفاده از VPN داشته باشید")
        print("\n   برای جزئیات بیشتر، فایل scraper.log را بررسی کنید.")
    
    logger.info("پایان فرآیند استخراج")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  عملیات توسط کاربر متوقف شد.")
        logger.info("عملیات توسط کاربر متوقف شد.")
    except Exception as e:
        print(f"\n❌ خطای غیرمنتظره: {e}")
        logger.error(f"خطای غیرمنتظره در اجرای اصلی: {e}", exc_info=True)