import random
from .base_page_zarplata import BasePageZarplata
from data.data_zarplata import get_random_cover_letter_zarplata


class ZarplataVacancyHandler(BasePageZarplata):
    def __init__(self, page, search_url):
        super().__init__(page)
        self.search_url = search_url
        self.skipped_employers = set()
        self.btn_selector = 'button:has-text("Откликнуться"), a:has-text("Откликнуться"), [class*="response"], [class*="apply"]'
        self.vacancy_card_selector = '[data-qa="vacancy-serp-item"], .vacancy-serp-item, .serp-item, .vacancy-item, .resume-search-item, .vacancy-card'
        self.next_page_selector = '.pager__item-next, .pager-next, a:has-text("Далее")'
        self.page_bar = '.pager, .b-pager, .pagination'

    def run_auto_apply_flow(self, max_pages=40):
        for current_page in range(1, max_pages + 1):
            print(f"\n=== ZARPLATA: РАБОТАЕМ НА СТРАНИЦЕ №{current_page} ===")
            self.page.wait_for_load_state("domcontentloaded")

            # Делаем скриншот для отладки
            self.page.screenshot(path=f"zarplata_page_{current_page}.png")

            # Проверяем количество кнопок отклика
            btn_count = self.page.locator(self.btn_selector).count()
            print(f"Найдено кнопок отклика: {btn_count}")

            # Проверяем сколько вообще элементов на странице
            all_items = self.page.locator('div, li, article').count()
            print(f"Всего элементов на странице: {all_items}")

            self.process_all_vacancies_on_page()
            if not self.go_to_next_page(current_page):
                break

    def process_all_vacancies_on_page(self):
        # 1. Что ДОЛЖНО быть (White-list)
        target_titles = ["qa", "тестировании", "тестировщик", "test",
                         "automation", "engineer", "автотест", "автоматизации", "quality assurance"]

        # 2. Что ЗАПРЕЩЕНО (Black-list)
        black_list_titles = ["lead", "лид", "senior", "сеньор", "руководитель",
                             "ведущий", "java", "Senior", "старший", "principal"]

        try:
            self.page.wait_for_selector(self.btn_selector, timeout=10000)
        except:
            print("Кнопки отклика не обнаружены.")
            return

        i = 0
        btn_count = self.page.locator(self.btn_selector).count()
        print(f"Всего кнопок отклика на странице: {btn_count}")

        while i < btn_count:
            try:
                print(f"\n--- Обрабатываем вакансию {i + 1}/{btn_count} ---")

                # Получаем текущую кнопку отклика
                current_btn = self.page.locator(self.btn_selector).nth(i)

                # Проверяем текст кнопки
                btn_text = current_btn.inner_text().strip()
                print(f"Текст кнопки: '{btn_text}'")

                # Пропускаем если уже откликались
                if "Откликнулись" in btn_text or "Отправлено" in btn_text or "Уже отклик" in btn_text:
                    print(f"[-] Уже откликались на вакансию {i}")
                    i += 1
                    continue

                card = None
                card_candidates = [
                    current_btn.locator('xpath=./ancestor::div[contains(@class, "vacancy")]'),
                    current_btn.locator('xpath=./ancestor::div[contains(@class, "serp")]'),
                    current_btn.locator('xpath=./ancestor::div[contains(@class, "item")]'),
                    current_btn.locator('xpath=./ancestor::article'),
                    current_btn.locator('xpath=./ancestor::li'),
                ]

                for candidate in card_candidates:
                    if candidate.count() > 0:
                        card = candidate.first
                        break
                if card is None:
                    card = self.page.locator(self.vacancy_card_selector).nth(i)

                if card is None or card.count() == 0:
                    print(f"Не найдена карточка для вакансии {i}, используем кнопку как якорь")
                    card = current_btn

                title = None
                title_selectors = [
                    'h3, h4',
                    '[data-qa="vacancy-title"]',
                    '.vacancy-title',
                    '.serp-item__title',
                    '.resume-search-item__name',
                    '.vacancy-serp-item__title',
                    'a[class*="title"], a[class*="name"]',
                    '.title, .name',
                    card.locator(
                        'xpath=.//*[contains(text(), "QA") or contains(text(), "Тестировщик") or contains(text(), "Engineer")]').first,
                ]

                for selector in title_selectors:
                    try:
                        if isinstance(selector, str):
                            title_element = card.locator(selector).first
                        else:
                            title_element = selector

                        if title_element and title_element.count() > 0:
                            title_text = title_element.inner_text().strip()
                            if title_text and len(title_text) > 3:
                                title = title_text
                                break
                    except:
                        continue

                # Если заголовок не нашли, пробуем получить его из атрибутов или просто пропускаем
                if title is None:
                    print(f"[-] Вакансия {i}: не найден заголовок, пропускаем")
                    # Делаем скриншот области кнопки для отладки
                    current_btn.scroll_into_view_if_needed()
                    self.wait_random(500, 800)
                    self.page.screenshot(path=f"debug_vacancy_{i}.png", clip=current_btn.bounding_box())
                    i += 1
                    continue

                # Гарантированное приведение к нижнему регистру для сравнения
                raw_title = title.lower().strip()
                print(f"Заголовок вакансии: '{title}'")

                # ГАРАНТИРОВАННЫЙ ФИЛЬТР (ЧЕРНЫЙ СПИСОК)
                black_word_found = False
                for black_word in black_list_titles:
                    if black_word.lower() in raw_title:
                        black_word_found = True
                        print(f"[-] СКИП (Black-list): В '{raw_title}' найдено запрещенное '{black_word}'")
                        break

                if black_word_found:
                    i += 1
                    continue

                # --- ФИЛЬТР ПО БЕЛОМУ СПИСКУ ---
                white_list_match = False
                for word in target_titles:
                    if word.lower() in raw_title:
                        white_list_match = True
                        break

                if not white_list_match:
                    print(f"[?] ПРОПУСК (Нецелевая): '{raw_title}'")
                    i += 1
                    continue

                # Если прошли все фильтры
                print(f"[+] ПОДХОДИТ: '{title}'")

                # Проверка работодателя
                employer = "Неизвестный"
                employer_selectors = [
                    '[data-qa="vacancy-employer"]',
                    '.company-name',
                    '.employer',
                    '.vacancy-serp-item__company',
                    '.resume-search-item__company',
                    'div[class*="company"], span[class*="company"]',
                    card.locator(
                        'xpath=.//*[contains(@class, "company") or contains(text(), "ООО") or contains(text(), "АО") or contains(text(), "ИП")]').first,
                ]

                for selector in employer_selectors:
                    try:
                        if isinstance(selector, str):
                            employer_element = card.locator(selector).first
                        else:
                            employer_element = selector

                        if employer_element and employer_element.count() > 0:
                            employer_text = employer_element.inner_text().strip()
                            if employer_text:
                                employer = employer_text
                                break
                    except:
                        continue

                print(f"Работодатель: {employer}")

                if employer in self.skipped_employers:
                    print(f"Пропускаем работодателя: {employer} (уже в списке пропущенных)")
                    i += 1
                    continue

                # Прокручиваем и кликаем
                print("Прокручиваем к кнопке...")
                current_btn.scroll_into_view_if_needed()
                self.wait_random(1000, 1500)

                print("Кликаем на кнопку отклика...")
                # Сохраняем текущий URL перед кликом
                current_url = self.page.url

                try:
                    current_btn.click()
                except Exception as click_error:
                    print(f"Ошибка клика: {click_error}, пробуем force click")
                    current_btn.click(force=True)

                self.wait_random(2000, 3000)

                # Проверяем изменился ли URL
                new_url = self.page.url
                print(f"URL до клика: {current_url}")
                print(f"URL после клика: {new_url}")

                if new_url == current_url:
                    print("URL не изменился после клика, возможно окно не открылось")
                    # Пробуем еще раз
                    current_btn.click(force=True)
                    self.wait_random(2000, 3000)

                # Проверка на вопросы/тесты
                if self._has_question_form():
                    print(f"(!) Скип теста у '{employer}'")
                    self.skipped_employers.add(employer)
                    self.page.goto(self.search_url)
                    self.page.wait_for_load_state("domcontentloaded")
                    i = 0  # Сброс индекса при перегрузке страницы
                    continue

                # Обработка модального окна отклика для Zarplata
                if not self._handle_zarplata_modal():
                    print("Ошибка при обработке модального окна")
                    self.page.goto(self.search_url)
                    self.page.wait_for_load_state("domcontentloaded")
                    i = 0
                    continue

                print(f"[✓] Успешно откликнулись на вакансию {i + 1}")
                i += 1

            except Exception as e:
                print(f"Ошибка на вакансии {i}: {str(e)[:200]}")
                import traceback
                print(f"Трассировка: {traceback.format_exc()[:500]}")
                i += 1

    def _has_question_form(self):
        """Проверяет наличие формы с вопросами"""
        try:
            question_indicators = [
                'text="ответить на вопросы"',
                'text="необходимо ответить"',
                'form:has-text("вопрос")',
                '.question-form',
                'input[type="text"][name*="answer"]'
            ]

            for indicator in question_indicators:
                if self.page.locator(indicator).is_visible(timeout=1000):
                    return True
        except:
            pass
        return False

    def _handle_zarplata_modal(self):
        """Обработка модального окна отклика на Zarplata"""
        try:
            # Ждем появления модального окна
            print("Ожидаем появления модального окна...")
            self.wait_random(2000, 3000)

            # Сначала делаем скриншот модального окна
            self.page.screenshot(path="zarplata_modal_before.png")

            # Проверяем, есть ли модальное окно вообще
            modal_indicators = [
                '.modal, .popup, .dialog, .response-form',
                'div[role="dialog"]',
                'div[class*="modal"]',
                'div[class*="popup"]'
            ]

            modal_found = False
            for indicator in modal_indicators:
                if self.page.locator(indicator).is_visible(timeout=2000):
                    modal_found = True
                    print(f"Найдено модальное окно: {indicator}")
                    break

            if not modal_found:
                print("Модальное окно не найдено, возможно отклик уже отправлен")
                return True

            # Пробуем найти поле для сопроводительного письма
            letter_filled = False
            letter_selectors = [
                'textarea[name="cover_letter"]',
                'textarea[placeholder*="письмо"]',
                'textarea[placeholder*="сообщение"]',
                'textarea',
                'input[type="text"][name*="message"]'
            ]

            for selector in letter_selectors:
                try:
                    letter_input = self.page.locator(selector).first
                    if letter_input.is_visible(timeout=1500):
                        if letter_input.is_enabled():
                            print(f"Нашли поле для письма: {selector}")
                            letter_input.fill(get_random_cover_letter_zarplata())
                            print("Заполнили сопроводительное письмо")
                            letter_filled = True
                            self.wait_random(800, 1200)
                            break
                except:
                    continue

            if not letter_filled:
                print("Поле для сопроводительного письма не найдено")

            # Ищем кнопку отправки
            submit_found = False
            submit_selectors = [
                'button:has-text("Отправить")',
                'button:has-text("Откликнуться")',
                'button:has-text("Отправить отклик")',
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Ответить")'
            ]

            for selector in submit_selectors:
                try:
                    submit_btn = self.page.locator(selector).first
                    if submit_btn.is_visible(timeout=1500):
                        print(f"Нашли кнопку отправки: {selector}")
                        submit_btn.click()
                        print("Нажали кнопку отправки")
                        submit_found = True
                        self.wait_random(2000, 3000)

                        # Проверяем успешность
                        success_indicators = [
                            'text="Отклик отправлен"',
                            'text="Ваш отклик отправлен"',
                            'text="Успешно"',
                            'text="Отправлено"'
                        ]

                        for success_indicator in success_indicators:
                            if self.page.locator(success_indicator).is_visible(timeout=2000):
                                print("[✓] Отклик успешно отправлен")
                                break

                        break
                except Exception as e:
                    print(f"Ошибка при клике на {selector}: {e}")
                    continue

            if not submit_found:
                print("Кнопка отправки не найдена")
                # Пробуем нажать Enter
                self.page.keyboard.press("Enter")
                print("Нажали Enter")
                self.wait_random(2000, 3000)

            # Закрываем модальное окно если осталось
            try:
                close_buttons = [
                    '.modal-close',
                    'button[aria-label="Закрыть"]',
                    'button:has-text("Закрыть")',
                    'button:has-text("×")'
                ]

                for close_btn_selector in close_buttons:
                    close_btn = self.page.locator(close_btn_selector).first
                    if close_btn.is_visible(timeout=1000):
                        close_btn.click()
                        print("Закрыли модальное окно")
                        self.wait_random(500, 800)
                        break
            except:
                pass

            # Снова делаем скриншот
            self.page.screenshot(path="zarplata_modal_after.png")

            return True

        except Exception as e:
            print(f"Ошибка при обработке модального окна: {e}")
            import traceback
            print(f"Трассировка модального окна: {traceback.format_exc()[:500]}")
            return False

    def go_to_next_page(self, current_page_num):
        print("Ищем пагинацию...")
        found = self.scroll_to_pagination(self.page_bar)
        if found:
            next_btn = self.page.locator(self.next_page_selector)
            if next_btn.is_visible():
                print("Нашли кнопку 'Далее'")
                next_btn.hover()
                self.wait_random(500, 1000)
                next_btn.click(force=True)
            else:
                print("Кнопки 'Далее' нет, ищем номер страницы")
                next_page_val = current_page_num + 1
                digit_selector = f'{self.page_bar} a:has-text("{next_page_val}"), {self.page_bar} button:has-text("{next_page_val}")'
                digit_btn = self.page.locator(digit_selector).first
                if digit_btn.is_visible():
                    digit_btn.click(force=True)
                else:
                    print("Не нашли следующую страницу")
                    return False
            try:
                self.page.wait_for_load_state("load", timeout=10000)
                self.wait_random(2000, 3000)
            except:
                pass
            self.search_url = self.page.url
            return True
        print("Пагинация не найдена")
        return False