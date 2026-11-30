'use strict';
(() => {
  const dictionary = {"Family Budget": {"en": "Family Budget", "ru": "Семейный бюджет", "kk": "Отбасылық бюджет"}, "Shared family budget": {"en": "Shared family budget", "ru": "Общий семейный бюджет", "kk": "Ортақ отбасылық бюджет"}, "Your family budget": {"en": "Your family budget", "ru": "Ваш семейный бюджет", "kk": "Сіздің отбасылық бюджетіңіз"}, "Income, expenses and balance, in one place for the whole household.": {"en": "Income, expenses and balance, in one place for the whole household.", "ru": "Доходы, расходы и баланс всей семьи в одном месте.", "kk": "Бүкіл отбасының кірісі, шығысы және балансы бір жерде."}, "Saved on this computer": {"en": "Saved on this computer", "ru": "Сохранено на этом компьютере", "kk": "Осы компьютерде сақталған"}, "Sign out": {"en": "Sign out", "ru": "Выйти", "kk": "Шығу"}, "Money report filters": {"en": "Money report filters", "ru": "Фильтры отчёта", "kk": "Есеп сүзгілері"}, "Month": {"en": "Month", "ru": "Месяц", "kk": "Ай"}, "From date": {"en": "From date", "ru": "Начальная дата", "kk": "Басталу күні"}, "To date": {"en": "To date", "ru": "Конечная дата", "kk": "Аяқталу күні"}, "Type": {"en": "Type", "ru": "Тип", "kk": "Түрі"}, "All types": {"en": "All types", "ru": "Все типы", "kk": "Барлық түрлер"}, "Income": {"en": "Income", "ru": "Доход", "kk": "Кіріс"}, "Expense": {"en": "Expense", "ru": "Расход", "kk": "Шығыс"}, "Expenses": {"en": "Expenses", "ru": "Расходы", "kk": "Шығындар"}, "Category": {"en": "Category", "ru": "Категория", "kk": "Санат"}, "All categories": {"en": "All categories", "ru": "Все категории", "kk": "Барлық санаттар"}, "Minimum, ₸": {"en": "Minimum, ₸", "ru": "Минимум, ₸", "kk": "Ең азы, ₸"}, "Maximum, ₸": {"en": "Maximum, ₸", "ru": "Максимум, ₸", "kk": "Ең көбі, ₸"}, "Note contains": {"en": "Note contains", "ru": "Текст заметки", "kk": "Жазба мәтіні"}, "Search notes": {"en": "Search notes", "ru": "Поиск по заметкам", "kk": "Жазбалардан іздеу"}, "Apply filters": {"en": "Apply filters", "ru": "Применить фильтры", "kk": "Сүзгілерді қолдану"}, "Reset": {"en": "Reset", "ru": "Сбросить", "kk": "Тазалау"}, "All transactions": {"en": "All transactions", "ru": "Все операции", "kk": "Барлық операциялар"}, "Balance": {"en": "Balance", "ru": "Баланс", "kk": "Баланс"}, "Selected report: income minus expenses": {"en": "Selected report: income minus expenses", "ru": "Выбранный отчёт: доходы минус расходы", "kk": "Таңдалған есеп: кіріс минус шығыс"}, "Money coming in": {"en": "Money coming in", "ru": "Поступления денег", "kk": "Ақша түсімі"}, "Money spent": {"en": "Money spent", "ru": "Потраченные деньги", "kk": "Жұмсалған ақша"}, "New transaction": {"en": "New transaction", "ru": "Новая операция", "kk": "Жаңа операция"}, "Add an income or an expense.": {"en": "Add an income or an expense.", "ru": "Добавьте доход или расход.", "kk": "Кіріс немесе шығыс қосыңыз."}, "Transaction type": {"en": "Transaction type", "ru": "Тип операции", "kk": "Операция түрі"}, "Amount, ₸": {"en": "Amount, ₸", "ru": "Сумма, ₸", "kk": "Сома, ₸"}, "For example, 2500": {"en": "For example, 2500", "ru": "Например, 2500", "kk": "Мысалы, 2500"}, "No spaces: 2500 or 2500.50": {"en": "No spaces: 2500 or 2500.50", "ru": "Без пробелов: 2500 или 2500.50", "kk": "Бос орынсыз: 2500 немесе 2500.50"}, "Date": {"en": "Date", "ru": "Дата", "kk": "Күні"}, "What did you spend money on?": {"en": "What did you spend money on?", "ru": "На что потратили деньги?", "kk": "Ақшаны неге жұмсадыңыз?"}, "For example, Cinema, Clothes, Medicine": {"en": "For example, Cinema, Clothes, Medicine", "ru": "Например, кино, одежда, лекарства", "kk": "Мысалы, кино, киім, дәрі"}, "Required for Other expenses.": {"en": "Required for Other expenses.", "ru": "Обязательно для «Прочих расходов».", "kk": "«Басқа шығыс» үшін міндетті."}, "Note": {"en": "Note", "ru": "Заметка", "kk": "Жазба"}, "optional": {"en": "optional", "ru": "необязательно", "kk": "міндетті емес"}, "For example, weekly groceries": {"en": "For example, weekly groceries", "ru": "Например, продукты на неделю", "kk": "Мысалы, апталық азық-түлік"}, "Save transaction": {"en": "Save transaction", "ru": "Сохранить операцию", "kk": "Операцияны сақтау"}, "Transactions": {"en": "Transactions", "ru": "Операции", "kk": "Операциялар"}, "No matching transactions": {"en": "No matching transactions", "ru": "Нет подходящих операций", "kk": "Сәйкес операциялар жоқ"}, "Add a transaction or change the filters.": {"en": "Add a transaction or change the filters.", "ru": "Добавьте операцию или измените фильтры.", "kk": "Операция қосыңыз немесе сүзгілерді өзгертіңіз."}, "The list, totals and charts use the same filters.": {"en": "The list, totals and charts use the same filters.", "ru": "Список, итоги и диаграммы используют одинаковые фильтры.", "kk": "Тізім, қорытынды және диаграммалар бірдей сүзгілерді қолданады."}, "Where your money goes": {"en": "Where your money goes", "ru": "На что уходят деньги", "kk": "Ақшаңыз қайда жұмсалады"}, "Each category's share of expenses": {"en": "Each category's share of expenses", "ru": "Доля каждой категории в расходах", "kk": "Әр санаттың шығындардағы үлесі"}, "Category Spending Limits": {"en": "Category Spending Limits", "ru": "Лимиты расходов по категориям", "kk": "Санаттар бойынша шығын шектері"}, "Set monthly spending caps for expense categories.": {"en": "Set monthly spending caps for expense categories.", "ru": "Установите месячные лимиты по категориям расходов.", "kk": "Шығыс санаттарына айлық шектер орнатыңыз."}, "Limit Amount, ₸": {"en": "Limit Amount, ₸", "ru": "Лимит, ₸", "kk": "Шек, ₸"}, "e.g. 30000": {"en": "e.g. 30000", "ru": "Например, 30000", "kk": "Мысалы, 30000"}, "Save Limit": {"en": "Save Limit", "ru": "Сохранить лимит", "kk": "Шекті сақтау"}, "No category spending limits set yet.": {"en": "No category spending limits set yet.", "ru": "Лимиты расходов пока не установлены.", "kk": "Шығын шектері әлі орнатылмаған."}, "Limit: {amount}": {"en": "Limit: {amount}", "ru": "Лимит: {amount}", "kk": "Шек: {amount}"}, "Category limit successfully saved!": {"en": "Category limit successfully saved!", "ru": "Лимит категории сохранён!", "kk": "Санат шегі сақталды!"}, "Could not save limit.": {"en": "Could not save limit.", "ru": "Не удалось сохранить лимит.", "kk": "Шекті сақтау мүмкін болмады."}, "Telegram · Password recovery & 2FA": {"en": "Telegram · Password recovery & 2FA", "ru": "Telegram · Восстановление пароля и 2FA", "kk": "Telegram · Құпиясөзді қалпына келтіру және 2FA"}, "Checking connection…": {"en": "Checking connection…", "ru": "Проверка соединения…", "kk": "Байланыс тексерілуде…"}, "Current password": {"en": "Current password", "ru": "Текущий пароль", "kk": "Қазіргі құпиясөз"}, "Link Telegram": {"en": "Link Telegram", "ru": "Привязать Telegram", "kk": "Telegram байланыстыру"}, "Open the bot and press Start": {"en": "Open the bot and press Start", "ru": "Откройте бота и нажмите Start", "kk": "Ботты ашып, Start басыңыз"}, "Двухфакторная аутентификация": {"en": "Two-factor authentication", "ru": "Двухфакторная аутентификация", "kk": "Екі факторлы аутентификация"}, "Текущий пароль": {"en": "Current password", "ru": "Текущий пароль", "kk": "Қазіргі құпиясөз"}, "Код из Telegram (6 цифр)": {"en": "Telegram code (6 digits)", "ru": "Код из Telegram (6 цифр)", "kk": "Telegram коды (6 сан)"}, "Включить 2FA": {"en": "Enable 2FA", "ru": "Включить 2FA", "kk": "2FA қосу"}, "Отключить 2FA": {"en": "Disable 2FA", "ru": "Отключить 2FA", "kk": "2FA өшіру"}, "Отмена": {"en": "Cancel", "ru": "Отмена", "kk": "Бас тарту"}, "Подтвердить код": {"en": "Confirm code", "ru": "Подтвердить код", "kk": "Кодты растау"}, "Настройка сохранена.": {"en": "Settings saved.", "ru": "Настройка сохранена.", "kk": "Баптау сақталды."}, "2FA включена: при входе нужен код из Telegram.": {"en": "2FA is enabled: sign in with a Telegram code.", "ru": "2FA включена: при входе нужен код из Telegram.", "kk": "2FA қосулы: кіру үшін Telegram коды қажет."}, "2FA выключена. Можно включить по желанию.": {"en": "2FA is disabled. You can enable it at any time.", "ru": "2FA выключена. Можно включить по желанию.", "kk": "2FA өшірулі. Қалауыңызша қосуға болады."}, "Начать заново / получить новый код": {"en": "Start again / request a new code", "ru": "Начать заново / получить новый код", "kk": "Қайта бастау / жаңа код алу"}, "Track, filter and review your budget": {"en": "Track, filter and review your budget", "ru": "Учитывайте, фильтруйте и анализируйте бюджет", "kk": "Бюджетті тіркеңіз, сүзіңіз және талдаңыз"}, "KZT · Shared family budget": {"en": "KZT · Shared family budget", "ru": "KZT · Общий семейный бюджет", "kk": "KZT · Ортақ отбасылық бюджет"}, "Compare Report": {"en": "Compare Report", "ru": "Сравнение отчётов", "kk": "Есептерді салыстыру"}, "Monthly expenses": {"en": "Monthly expenses", "ru": "Расходы по месяцам", "kk": "Айлық шығындар"}, "Compare total expenses for two months. Report filters do not affect this comparison.": {"en": "Compare total expenses for two months. Report filters do not affect this comparison.", "ru": "Сравните все расходы за два месяца. Фильтры отчёта не влияют на сравнение.", "kk": "Екі айдың барлық шығынын салыстырыңыз. Есеп сүзгілері салыстыруға әсер етпейді."}, "First month": {"en": "First month", "ru": "Первый месяц", "kk": "Бірінші ай"}, "Second month": {"en": "Second month", "ru": "Второй месяц", "kk": "Екінші ай"}, "Compare": {"en": "Compare", "ru": "Сравнить", "kk": "Салыстыру"}, "Difference · second minus first": {"en": "Difference · second minus first", "ru": "Разница · второй минус первый", "kk": "Айырма · екінші минус бірінші"}, "Change from first month": {"en": "Change from first month", "ru": "Изменение относительно первого месяца", "kk": "Бірінші айға қатысты өзгеріс"}, "N/A · first month has no expenses": {"en": "N/A · first month has no expenses", "ru": "Не рассчитывается · в первом месяце нет расходов", "kk": "Есептелмейді · бірінші айда шығын жоқ"}, "Expenses increased": {"en": "Expenses increased", "ru": "Расходы выросли", "kk": "Шығындар артты"}, "Expenses decreased": {"en": "Expenses decreased", "ru": "Расходы снизились", "kk": "Шығындар азайды"}, "Expenses are unchanged": {"en": "Expenses are unchanged", "ru": "Расходы не изменились", "kk": "Шығындар өзгермеді"}, "Select two valid months in YYYY-MM format.": {"en": "Select two valid months in YYYY-MM format.", "ru": "Выберите два корректных месяца в формате ГГГГ-ММ.", "kk": "ЖЖЖЖ-АА пішімінде екі дұрыс айды таңдаңыз."}, "Language": {"en": "Language", "ru": "Язык", "kk": "Тіл"}, "Theme": {"en": "Theme", "ru": "Тема", "kk": "Тақырып"}, "Light": {"en": "Light", "ru": "Светлая", "kk": "Ашық"}, "Dark": {"en": "Dark", "ru": "Тёмная", "kk": "Қараңғы"}, "Salary": {"en": "Salary", "ru": "Зарплата", "kk": "Жалақы"}, "Side income": {"en": "Side income", "ru": "Дополнительный доход", "kk": "Қосымша табыс"}, "Other income": {"en": "Other income", "ru": "Прочий доход", "kk": "Басқа кіріс"}, "Groceries": {"en": "Groceries", "ru": "Продукты", "kk": "Азық-түлік"}, "Transport": {"en": "Transport", "ru": "Транспорт", "kk": "Көлік"}, "Utilities": {"en": "Utilities", "ru": "Коммунальные услуги", "kk": "Коммуналдық"}, "Leisure": {"en": "Leisure", "ru": "Отдых", "kk": "Демалыс"}, "Other expenses": {"en": "Other expenses", "ru": "Прочие расходы", "kk": "Басқа шығыс"}, "No note": {"en": "No note", "ru": "Без заметки", "kk": "Жазба жоқ"}, "Spent": {"en": "Spent", "ru": "Потрачено", "kk": "Жұмсалды"}, "Delete transaction": {"en": "Delete transaction", "ru": "Удалить операцию", "kk": "Операцияны жою"}, "Spending breakdown by category": {"en": "Spending breakdown by category", "ru": "Расходы по категориям", "kk": "Санаттар бойынша шығындар"}, "Add an expense to see your spending breakdown.": {"en": "Add an expense to see your spending breakdown.", "ru": "Добавьте расход, чтобы увидеть распределение.", "kk": "Шығындардың бөлінісін көру үшін шығыс қосыңыз."}, "{n} records": {"en": "{n} records", "ru": "Операций: {n}", "kk": "Операциялар: {n}"}, "{n} matching records · Filters applied": {"en": "{n} matching records · Filters applied", "ru": "Найдено: {n} · Фильтры применены", "kk": "Табылды: {n} · Сүзгілер қолданылды"}, "Saving…": {"en": "Saving…", "ru": "Сохранение…", "kk": "Сақталуда…"}, "Transaction saved": {"en": "Transaction saved", "ru": "Операция сохранена", "kk": "Операция сақталды"}, "Could not delete transaction.": {"en": "Could not delete transaction.", "ru": "Не удалось удалить операцию.", "kk": "Операцияны жою мүмкін болмады."}, "Your family budget,": {"en": "Your family budget,", "ru": "Ваш семейный бюджет,", "kk": "Сіздің отбасылық бюджетіңіз,"}, "under shared control": {"en": "under shared control", "ru": "под общим контролем", "kk": "ортақ бақылауда"}, "Your household's income, expenses and balance in one place.": {"en": "Your household's income, expenses and balance in one place.", "ru": "Доходы, расходы и баланс вашей семьи в одном месте.", "kk": "Отбасыңыздың кірісі, шығысы және балансы бір жерде."}, "Log spending in seconds": {"en": "Log spending in seconds", "ru": "Записывайте расходы за секунды", "kk": "Шығындарды тез тіркеңіз"}, "See where your money goes": {"en": "See where your money goes", "ru": "Следите, куда уходят деньги", "kk": "Ақшаның қайда кететінін бақылаңыз"}, "Manage the budget together": {"en": "Manage the budget together", "ru": "Управляйте бюджетом вместе", "kk": "Бюджетті бірге басқарыңыз"}, "Sign in to your budget": {"en": "Sign in to your budget", "ru": "Вход в бюджет", "kk": "Бюджетке кіру"}, "Enter your account details.": {"en": "Enter your account details.", "ru": "Введите данные аккаунта.", "kk": "Тіркелгі деректерін енгізіңіз."}, "Username or phone number": {"en": "Username or phone number", "ru": "Логин или номер телефона", "kk": "Логин немесе телефон нөмірі"}, "Username or +7 777 123 45 67": {"en": "Username or +7 777 123 45 67", "ru": "Логин или +7 777 123 45 67", "kk": "Логин немесе +7 777 123 45 67"}, "Password": {"en": "Password", "ru": "Пароль", "kk": "Құпиясөз"}, "Your password": {"en": "Your password", "ru": "Ваш пароль", "kk": "Құпиясөзіңіз"}, "Sign in": {"en": "Sign in", "ru": "Войти", "kk": "Кіру"}, "Create account": {"en": "Create account", "ru": "Создать аккаунт", "kk": "Тіркелгі жасау"}, "Forgot password?": {"en": "Forgot password?", "ru": "Забыли пароль?", "kk": "Құпиясөзді ұмыттыңыз ба?"}, "Everyone in the household sees the shared budget. Sign out on shared devices.": {"en": "Everyone in the household sees the shared budget. Sign out on shared devices.", "ru": "Все участники видят общий бюджет. Выходите из аккаунта на общих устройствах.", "kk": "Барлық қатысушылар ортақ бюджетті көреді. Ортақ құрылғыда тіркелгіден шығыңыз."}, "Create your account": {"en": "Create your account", "ru": "Создание аккаунта", "kk": "Тіркелгі жасау"}, "Enter a username, phone number and password.": {"en": "Enter a username, phone number and password.", "ru": "Введите логин, номер телефона и пароль.", "kk": "Логин, телефон нөмірі және құпиясөз енгізіңіз."}, "Username": {"en": "Username", "ru": "Логин", "kk": "Логин"}, "Choose a username": {"en": "Choose a username", "ru": "Придумайте логин", "kk": "Логин таңдаңыз"}, "Phone number": {"en": "Phone number", "ru": "Номер телефона", "kk": "Телефон нөмірі"}, "Include the country code. Link Telegram with a button after signing up.": {"en": "Include the country code. Link Telegram with a button after signing up.", "ru": "Укажите код страны. После регистрации привяжите Telegram кнопкой.", "kk": "Ел кодын көрсетіңіз. Тіркелген соң Telegram-ды батырмамен байланыстырыңыз."}, "At least 8 characters": {"en": "At least 8 characters", "ru": "Не менее 8 символов", "kk": "Кемінде 8 таңба"}, "Repeat password": {"en": "Repeat password", "ru": "Повторите пароль", "kk": "Құпиясөзді қайталаңыз"}, "Enter the password again": {"en": "Enter the password again", "ru": "Введите пароль повторно", "kk": "Құпиясөзді қайта енгізіңіз"}, "Back to sign in": {"en": "Back to sign in", "ru": "Вернуться ко входу", "kk": "Кіруге оралу"}, "Usernames are unique. Different people may use the same password.": {"en": "Usernames are unique. Different people may use the same password.", "ru": "Логины уникальны. У разных людей могут быть одинаковые пароли.", "kk": "Логиндер бірегей. Әртүрлі адамдар бірдей құпиясөз қолдана алады."}, "Get a four-digit code in the Telegram account you linked earlier.": {"en": "Get a four-digit code in the Telegram account you linked earlier.", "ru": "Получите четырёхзначный код в ранее привязанном Telegram.", "kk": "Бұрын байланыстырылған Telegram-нан төрт таңбалы код алыңыз."}, "If Telegram was not linked, automatic recovery is unavailable. Contact the site owner.": {"en": "If Telegram was not linked, automatic recovery is unavailable. Contact the site owner.", "ru": "Без привязанного Telegram автоматическое восстановление недоступно. Обратитесь к владельцу сайта.", "kk": "Telegram байланыстырылмаса, автоматты қалпына келтіру қолжетімсіз. Сайт иесіне хабарласыңыз."}, "Send code to Telegram": {"en": "Send code to Telegram", "ru": "Отправить код в Telegram", "kk": "Telegram-ға код жіберу"}, "Code from Telegram": {"en": "Code from Telegram", "ru": "Код из Telegram", "kk": "Telegram коды"}, "New password": {"en": "New password", "ru": "Новый пароль", "kk": "Жаңа құпиясөз"}, "Save new password": {"en": "Save new password", "ru": "Сохранить новый пароль", "kk": "Жаңа құпиясөзді сақтау"}, "Signing in…": {"en": "Signing in…", "ru": "Вход…", "kk": "Кіруде…"}, "Sign in failed.": {"en": "Sign in failed.", "ru": "Не удалось войти.", "kk": "Кіру мүмкін болмады."}, "Cannot connect. Start the server and try again.": {"en": "Cannot connect. Start the server and try again.", "ru": "Нет соединения. Запустите сервер и попробуйте снова.", "kk": "Байланыс жоқ. Серверді қосып, қайталап көріңіз."}, "Please sign in again.": {"en": "Please sign in again.", "ru": "Войдите повторно.", "kk": "Қайта кіріңіз."}, "Request failed.": {"en": "Request failed.", "ru": "Ошибка запроса.", "kk": "Сұрау қатесі."}, "Incorrect username or password.": {"en": "Incorrect username or password.", "ru": "Неверный логин или пароль.", "kk": "Логин немесе құпиясөз қате."}, "The bot has not been set up by the site owner yet.": {"en": "The bot has not been set up by the site owner yet.", "ru": "Владелец сайта ещё не настроил бота.", "kk": "Сайт иесі ботты әлі баптамаған."}, "Telegram is linked. Password recovery is available.": {"en": "Telegram is linked. Password recovery is available.", "ru": "Telegram привязан. Восстановление пароля доступно.", "kk": "Telegram байланыстырылған. Құпиясөзді қалпына келтіруге болады."}, "Link Telegram in advance to receive recovery codes.": {"en": "Link Telegram in advance to receive recovery codes.", "ru": "Привяжите Telegram для получения кодов восстановления.", "kk": "Қалпына келтіру кодтарын алу үшін Telegram байланыстырыңыз."}, "Open the link and press Start within 5 minutes. Do not share the link.": {"en": "Open the link and press Start within 5 minutes. Do not share the link.", "ru": "Откройте ссылку и нажмите Start в течение 5 минут. Не делитесь ссылкой.", "kk": "Сілтемені ашып, 5 минут ішінде Start басыңыз. Сілтемені бөліспеңіз."}, "Cannot connect to the server. Start it and reload this page.": {"en": "Cannot connect to the server. Start it and reload this page.", "ru": "Нет соединения с сервером. Запустите его и обновите страницу.", "kk": "Сервермен байланыс жоқ. Оны қосып, бетті жаңартыңыз."}, "Could not sign out. Check your connection and try again.": {"en": "Could not sign out. Check your connection and try again.", "ru": "Не удалось выйти. Проверьте соединение и повторите.", "kk": "Шығу мүмкін болмады. Байланысты тексеріп, қайталаңыз."}, "Transaction saved, but the list could not refresh. Reload the page.": {"en": "Transaction saved, but the list could not refresh. Reload the page.", "ru": "Операция сохранена, но список не обновился. Обновите страницу.", "kk": "Операция сақталды, бірақ тізім жаңармады. Бетті жаңартыңыз."}, "Connection lost. Refresh and check for the record before trying again.": {"en": "Connection lost. Refresh and check for the record before trying again.", "ru": "Соединение потеряно. Обновите страницу и проверьте запись перед повтором.", "kk": "Байланыс үзілді. Қайталаудан бұрын бетті жаңартып, жазбаны тексеріңіз."}, "Код отправлен в Telegram. Действует 5 минут. Новый код можно запросить через минуту.": {"ru": "Код отправлен в Telegram. Действует 5 минут. Новый код можно запросить через минуту.", "en": "A code was sent to Telegram. Valid for 5 minutes. Request another code after one minute.", "kk": "Код Telegram-ға жіберілді. 5 минут жарамды. Жаңа кодты бір минуттан кейін сұраңыз."}, "Код отправлен в Telegram. Действует 5 минут. Для нового кода нажмите «Отмена» и повторите через минуту.": {"ru": "Код отправлен в Telegram. Действует 5 минут. Для нового кода нажмите «Отмена» и повторите через минуту.", "en": "A code was sent to Telegram. Valid for 5 minutes. For a new code, press Cancel and try again after one minute.", "kk": "Код Telegram-ға жіберілді. 5 минут жарамды. Жаңа код үшін «Бас тарту» басып, бір минуттан кейін қайталаңыз."}, "Telegram-бот ещё не настроен владельцем сайта.": {"ru": "Telegram-бот ещё не настроен владельцем сайта.", "en": "The site owner has not configured the Telegram bot yet.", "kk": "Сайт иесі Telegram ботын әлі баптамаған."}, "Бот ещё подключается. Повторите через несколько секунд.": {"ru": "Бот ещё подключается. Повторите через несколько секунд.", "en": "The bot is connecting. Try again in a few seconds.", "kk": "Бот қосылуда. Бірнеше секундтан кейін қайталаңыз."}, "Введите логин.": {"ru": "Введите логин.", "en": "Enter your username.", "kk": "Логиніңізді енгізіңіз."}, "Слишком много попыток. Попробуйте позже.": {"ru": "Слишком много попыток. Попробуйте позже.", "en": "Too many attempts. Try again later.", "kk": "Тым көп әрекет. Кейінірек қайталаңыз."}, "Сначала отключите 2FA, подтвердив код из Telegram.": {"ru": "Сначала отключите 2FA, подтвердив код из Telegram.", "en": "First disable 2FA using a Telegram confirmation code.", "kk": "Алдымен Telegram кодымен растап, 2FA өшіріңіз."}, "Введите текущий пароль.": {"ru": "Введите текущий пароль.", "en": "Enter your current password.", "kk": "Қазіргі құпиясөзіңізді енгізіңіз."}, "Неверный текущий пароль.": {"ru": "Неверный текущий пароль.", "en": "Incorrect current password.", "kk": "Қазіргі құпиясөз қате."}, "Не удалось отправить код. Повторите через минуту.": {"ru": "Не удалось отправить код. Повторите через минуту.", "en": "Could not send the code. Try again in one minute.", "kk": "Код жіберілмеді. Бір минуттан кейін қайталаңыз."}, "Введите код из четырёх цифр.": {"ru": "Введите код из четырёх цифр.", "en": "Enter the four-digit code.", "kk": "Төрт таңбалы кодты енгізіңіз."}, "Код неверный или истёк.": {"ru": "Код неверный или истёк.", "en": "The code is incorrect or expired.", "kk": "Код қате немесе мерзімі өткен."}, "Пароль должен содержать от 8 до 128 символов.": {"ru": "Пароль должен содержать от 8 до 128 символов.", "en": "Password must contain 8 to 128 characters.", "kk": "Құпиясөз 8–128 таңбадан тұруы керек."}, "Пароли не совпадают.": {"ru": "Пароли не совпадают.", "en": "Passwords do not match.", "kk": "Құпиясөздер сәйкес емес."}, "Сначала привяжите Telegram.": {"ru": "Сначала привяжите Telegram.", "en": "Link Telegram first.", "kk": "Алдымен Telegram байланыстырыңыз."}, "Введите код из Telegram.": {"ru": "Введите код из Telegram.", "en": "Enter the code from Telegram.", "kk": "Telegram кодын енгізіңіз."}, "Код неверный или истёк. Начните заново.": {"ru": "Код неверный или истёк. Начните заново.", "en": "The code is incorrect or expired. Start again.", "kk": "Код қате немесе мерзімі өткен. Қайта бастаңыз."}, "Пароль изменён. Начните заново.": {"ru": "Пароль изменён. Начните заново.", "en": "Password changed. Start again.", "kk": "Құпиясөз өзгерді. Қайта бастаңыз."}, "Выберите включение или отключение 2FA.": {"ru": "Выберите включение или отключение 2FA.", "en": "Choose whether to enable or disable 2FA.", "kk": "2FA қосу немесе өшіруді таңдаңыз."}, "Лимит можно установить только для категорий расходов.": {"ru": "Лимит можно установить только для категорий расходов.", "en": "Limits can only be set for expense categories.", "kk": "Шекті тек шығыс санаттарына орнатуға болады."}, "Введите корректную сумму лимита.": {"ru": "Введите корректную сумму лимита.", "en": "Enter a valid spending limit.", "kk": "Дұрыс шығын шегін енгізіңіз."}, "Сумма лимита вне допустимого диапазона.": {"ru": "Сумма лимита вне допустимого диапазона.", "en": "The spending limit is out of range.", "kk": "Шығын шегі рұқсат етілген ауқымнан тыс."}, "Введите номер в международном формате, например +7 777 123 45 67.": {"ru": "Введите номер в международном формате, например +7 777 123 45 67.", "en": "Enter an international phone number, for example +7 777 123 45 67.", "kk": "Халықаралық телефон нөмірін енгізіңіз, мысалы +7 777 123 45 67."}, "Нужен код страны и знак +, например +7 777 123 45 67.": {"ru": "Нужен код страны и знак +, например +7 777 123 45 67.", "en": "Include + and the country code, for example +7 777 123 45 67.", "kk": "+ белгісі мен ел кодын көрсетіңіз, мысалы +7 777 123 45 67."}, "Invalid report filters.": {"en": "Invalid report filters.", "ru": "Некорректные фильтры отчёта.", "kk": "Есеп сүзгілері қате."}, "Use YYYY-MM for month.": {"en": "Use YYYY-MM for month.", "ru": "Используйте формат ГГГГ-ММ.", "kk": "ЖЖЖЖ-АА пішімін қолданыңыз."}, "Invalid month.": {"en": "Invalid month.", "ru": "Некорректный месяц.", "kk": "Ай қате."}, "Start date must not follow end date.": {"en": "Start date must not follow end date.", "ru": "Начальная дата не может быть позже конечной.", "kk": "Басталу күні аяқталу күнінен кейін болмауы керек."}, "Invalid transaction type.": {"en": "Invalid transaction type.", "ru": "Некорректный тип операции.", "kk": "Операция түрі қате."}, "Invalid category.": {"en": "Invalid category.", "ru": "Некорректная категория.", "kk": "Санат қате."}, "Invalid amount filter.": {"en": "Invalid amount filter.", "ru": "Некорректный фильтр суммы.", "kk": "Сома сүзгісі қате."}, "Amount filter is too large.": {"en": "Amount filter is too large.", "ru": "Сумма фильтра слишком велика.", "kk": "Сүзгі сомасы тым үлкен."}, "Minimum amount must not exceed maximum.": {"en": "Minimum amount must not exceed maximum.", "ru": "Минимум не должен превышать максимум.", "kk": "Ең аз сома ең көп сомадан аспауы керек."}, "Search must contain no more than 120 characters.": {"en": "Search must contain no more than 120 characters.", "ru": "Поиск должен содержать не более 120 символов.", "kk": "Іздеу мәтіні 120 таңбадан аспауы керек."}, "Choose income or expense.": {"en": "Choose income or expense.", "ru": "Выберите доход или расход.", "kk": "Кіріс немесе шығыс таңдаңыз."}, "Choose a category that matches the transaction type.": {"en": "Choose a category that matches the transaction type.", "ru": "Выберите категорию, соответствующую типу операции.", "kk": "Операция түріне сәйкес санатты таңдаңыз."}, "Enter a positive amount with up to two decimal places (for example, 1500.50).": {"en": "Enter a positive amount with up to two decimal places (for example, 1500.50).", "ru": "Введите положительную сумму с точностью до двух знаков, например 1500.50.", "kk": "Екі ондық таңбаға дейінгі оң соманы енгізіңіз, мысалы 1500.50."}, "Amount must be between 0.01 and 1,000,000,000 KZT.": {"en": "Amount must be between 0.01 and 1,000,000,000 KZT.", "ru": "Сумма должна быть от 0.01 до 1 000 000 000 ₸.", "kk": "Сома 0.01 мен 1 000 000 000 ₸ аралығында болуы керек."}, "Enter a valid date in YYYY-MM-DD format.": {"en": "Enter a valid date in YYYY-MM-DD format.", "ru": "Введите корректную дату в формате ГГГГ-ММ-ДД.", "kk": "ЖЖЖЖ-АА-КК пішіміндегі дұрыс күнді енгізіңіз."}, "Note must contain no more than 120 characters.": {"en": "Note must contain no more than 120 characters.", "ru": "Заметка должна содержать не более 120 символов.", "kk": "Жазба 120 таңбадан аспауы керек."}, "Description must contain no more than 120 characters.": {"en": "Description must contain no more than 120 characters.", "ru": "Описание должно содержать не более 120 символов.", "kk": "Сипаттама 120 таңбадан аспауы керек."}, "Please describe what you spent money on.": {"en": "Please describe what you spent money on.", "ru": "Укажите, на что потратили деньги.", "kk": "Ақшаны неге жұмсағаныңызды көрсетіңіз."}, "A custom description is only allowed for Other expenses.": {"en": "A custom description is only allowed for Other expenses.", "ru": "Своё описание доступно только для «Прочих расходов».", "kk": "Өз сипаттамаңызды тек «Басқа шығыс» үшін қосуға болады."}, "Enter a username and a password twice.": {"en": "Enter a username and a password twice.", "ru": "Введите логин и дважды пароль.", "kk": "Логин мен құпиясөзді екі рет енгізіңіз."}, "Username must be 3 to 40 characters: letters, digits, dot, dash or underscore.": {"en": "Username must be 3 to 40 characters: letters, digits, dot, dash or underscore.", "ru": "Логин: 3–40 символов, буквы, цифры, точка, дефис или подчёркивание.", "kk": "Логин: 3–40 таңба, әріп, сан, нүкте, дефис немесе астын сызу."}, "Password must contain 8 to 128 characters.": {"en": "Password must contain 8 to 128 characters.", "ru": "Пароль должен содержать от 8 до 128 символов.", "kk": "Құпиясөз 8–128 таңбадан тұруы керек."}, "Passwords do not match. An error occurred when repeating the password, please enter it again.": {"en": "Passwords do not match. An error occurred when repeating the password, please enter it again.", "ru": "Пароли не совпадают. Введите пароль повторно.", "kk": "Құпиясөздер сәйкес емес. Қайта енгізіңіз."}, "Enter your username and password.": {"en": "Enter your username and password.", "ru": "Введите логин и пароль.", "kk": "Логин мен құпиясөзді енгізіңіз."}, "Registration is not available.": {"en": "Registration is not available.", "ru": "Регистрация недоступна.", "kk": "Тіркелу қолжетімсіз."}, "Repeated report filters are not allowed.": {"en": "Repeated report filters are not allowed.", "ru": "Повторяющиеся фильтры недопустимы.", "kk": "Қайталанатын сүзгілерге рұқсат жоқ."}, "Database unavailable. Please try again.": {"en": "Database unavailable. Please try again.", "ru": "База данных недоступна. Попробуйте снова.", "kk": "Дерекқор қолжетімсіз. Қайталап көріңіз."}, "Too many attempts. Try again in 60 seconds.": {"en": "Too many attempts. Try again in 60 seconds.", "ru": "Слишком много попыток. Повторите через минуту.", "kk": "Тым көп әрекет. Бір минуттан кейін қайталаңыз."}, "This username is already in use. Please choose another one.": {"en": "This username is already in use. Please choose another one.", "ru": "Этот логин занят. Выберите другой.", "kk": "Бұл логин бос емес. Басқасын таңдаңыз."}, "Read-only demo · sample data only": {"en": "Read-only demo · sample data only", "ru": "Деморежим · только просмотр примеров", "kk": "Демо режим · тек мысалдарды қарау"}, "Passwords do not match. Please repeat the password.": {"en": "Passwords do not match. Please repeat the password.", "ru": "Пароли не совпадают. Повторите пароль.", "kk": "Құпиясөздер сәйкес емес. Қайталаңыз."}, "Creating account…": {"en": "Creating account…", "ru": "Создание аккаунта…", "kk": "Тіркелгі жасалуда…"}, "Registration failed.": {"en": "Registration failed.", "ru": "Не удалось зарегистрироваться.", "kk": "Тіркелу мүмкін болмады."}, "Cannot connect to the server.": {"en": "Cannot connect to the server.", "ru": "Нет соединения с сервером.", "kk": "Сервермен байланыс жоқ."}, "Password changed. Go back to sign in and use your new password.": {"en": "Password changed. Go back to sign in and use your new password.", "ru": "Пароль изменён. Вернитесь ко входу и используйте новый пароль.", "kk": "Құпиясөз өзгертілді. Кіру бетіне оралып, жаңа құпиясөзді қолданыңыз."}, "Sign in · Family Budget": {"en": "Sign in · Family Budget", "ru": "Вход · Семейный бюджет", "kk": "Кіру · Отбасылық бюджет"}, "Create account · Family Budget": {"en": "Create account · Family Budget", "ru": "Регистрация · Семейный бюджет", "kk": "Тіркелу · Отбасылық бюджет"}, "Password recovery · Family Budget": {"en": "Password recovery · Family Budget", "ru": "Восстановление пароля · Семейный бюджет", "kk": "Құпиясөзді қалпына келтіру · Отбасылық бюджет"}, "Username or phone is already in use. Логин или номер уже занят.": {"en": "Username or phone is already in use. Логин или номер уже занят.", "ru": "Логин или номер уже занят.", "kk": "Логин немесе нөмір бос емес."}, "Detailed Report": {"en": "Detailed Report", "ru": "Подробный отчёт", "kk": "Толық есеп"}, "Uses the filters above. All amounts and tables refer to the same visible transactions.": {"en": "Uses the filters above. All amounts and tables refer to the same visible transactions.", "ru": "Используются фильтры выше. Суммы и таблицы рассчитаны по одним и тем же доступным операциям.", "kk": "Жоғарыдағы сүзгілер қолданылады. Сомалар мен кестелер бірдей қолжетімді операциялар бойынша есептеледі."}, "Average expense": {"en": "Average expense", "ru": "Средний расход", "kk": "Орташа шығыс"}, "Largest expense": {"en": "Largest expense", "ru": "Самый большой расход", "kk": "Ең үлкен шығыс"}, "Expense records": {"en": "Expense records", "ru": "Количество расходов", "kk": "Шығыс саны"}, "By category": {"en": "By category", "ru": "По категориям", "kk": "Санаттар бойынша"}, "By month": {"en": "By month", "ru": "По месяцам", "kk": "Айлар бойынша"}, "By member": {"en": "By member", "ru": "По участникам", "kk": "Қатысушылар бойынша"}, "All transaction details": {"en": "All transaction details", "ru": "Все сведения об операциях", "kk": "Операциялар туралы толық мәлімет"}, "Records": {"en": "Records", "ru": "Операций", "kk": "Операциялар"}, "Total, ₸": {"en": "Total, ₸", "ru": "Итого, ₸", "kk": "Барлығы, ₸"}, "Author": {"en": "Author", "ru": "Автор", "kk": "Автор"}, "Description": {"en": "Description", "ru": "Описание", "kk": "Сипаттама"}, "Actions": {"en": "Actions", "ru": "Действия", "kk": "Әрекеттер"}, "Edit": {"en": "Edit", "ru": "Изменить", "kk": "Өзгерту"}, "Edit transaction": {"en": "Edit transaction", "ru": "Редактирование операции", "kk": "Операцияны өңдеу"}, "Save changes": {"en": "Save changes", "ru": "Сохранить изменения", "kk": "Өзгерістерді сақтау"}, "Cancel edit": {"en": "Cancel edit", "ru": "Отменить редактирование", "kk": "Өңдеуден бас тарту"}, "Family members": {"en": "Family members", "ru": "Участники семьи", "kk": "Отбасы мүшелері"}, "New accounts start as Child. Only Parent can change other members' roles.": {"en": "New accounts start as Child. Only Parent can change other members' roles.", "ru": "Новые аккаунты получают роль Child. Только Parent может менять роли других участников.", "kk": "Жаңа тіркелгілер Child рөлін алады. Басқа мүшелердің рөлін тек Parent өзгерте алады."}, "New accounts start as Child. Parent can grant Parent access later.": {"en": "New accounts start as Child. Parent can grant Parent access later.", "ru": "Новый аккаунт получит роль Child. Позже Parent может предоставить права Parent.", "kk": "Жаңа тіркелгі Child рөлін алады. Кейін Parent оған Parent құқығын бере алады."}, "Parent sees the family budget. Child sees only their own transactions. Sign out on shared devices.": {"en": "Parent sees the family budget. Child sees only their own transactions. Sign out on shared devices.", "ru": "Parent видит бюджет семьи. Child видит только свои операции. Выходите из аккаунта на общих устройствах.", "kk": "Parent отбасы бюджетін көреді. Child тек өз операцияларын көреді. Ортақ құрылғыда тіркелгіден шығыңыз."}, "Role": {"en": "Role", "ru": "Роль", "kk": "Рөл"}, "Parent": {"en": "Parent", "ru": "Родитель", "kk": "Ата-ана"}, "Child": {"en": "Child", "ru": "Ребёнок", "kk": "Бала"}, "Demo": {"en": "Demo", "ru": "Демо", "kk": "Демо"}, "All family transactions": {"en": "All family transactions", "ru": "Все операции семьи", "kk": "Отбасының барлық операциялары"}, "Only your transactions": {"en": "Only your transactions", "ru": "Только ваши операции", "kk": "Тек өз операцияларыңыз"}, "Role saved": {"en": "Role saved", "ru": "Роль сохранена", "kk": "Рөл сақталды"}, "Expense comparison by category": {"en": "Expense comparison by category", "ru": "Сравнение расходов по категориям", "kk": "Санаттар бойынша шығындарды салыстыру"}, "Difference": {"en": "Difference", "ru": "Разница", "kk": "Айырма"}, "Transaction not found.": {"en": "Transaction not found.", "ru": "Операция не найдена.", "kk": "Операция табылмады."}, "Invalid transaction ID.": {"en": "Invalid transaction ID.", "ru": "Некорректный ID операции.", "kk": "Операция ID қате."}, "You can only change your own transactions.": {"en": "You can only change your own transactions.", "ru": "Можно изменять только свои операции.", "kk": "Тек өз операцияларыңызды өзгерте аласыз."}, "Only Parent can manage members and spending limits.": {"en": "Only Parent can manage members and spending limits.", "ru": "Только Parent может управлять участниками и лимитами.", "kk": "Қатысушылар мен шектерді тек Parent басқара алады."}, "Choose a valid member and role.": {"en": "Choose a valid member and role.", "ru": "Выберите корректного участника и роль.", "kk": "Дұрыс қатысушы мен рөлді таңдаңыз."}, "You cannot change your own role.": {"en": "You cannot change your own role.", "ru": "Нельзя изменять свою роль.", "kk": "Өз рөліңізді өзгерте алмайсыз."}, "Member not found or protected.": {"en": "Member not found or protected.", "ru": "Участник не найден или защищён.", "kk": "Қатысушы табылмады немесе қорғалған."}};
  Object.assign(dictionary, {
  "Password changed. Sign in with your new password.": {
    "en": "Password changed. Sign in with your new password.",
    "ru": "Пароль изменён. Войдите с новым паролем.",
    "kk": "Құпиясөз өзгертілді. Жаңа құпиясөзбен кіріңіз."
  },
  "Use 10 to 128 characters including an uppercase English letter, a lowercase English letter, a digit, and a special character such as ! or #.": {
    "en": "Use 10 to 128 characters including an uppercase English letter, a lowercase English letter, a digit, and a special character such as ! or #.",
    "ru": "Используйте от 10 до 128 символов, включая заглавную и строчную английские буквы, цифру и спецсимвол, например ! или #.",
    "kk": "10–128 таңба қолданыңыз. Бас және кіші ағылшын әрпі, сан және ! не # сияқты арнайы таңба қажет."
  },
  "Change password": {
    "en": "Change password",
    "ru": "Изменить пароль",
    "kk": "Құпиясөзді өзгерту"
  },
  "Current password is incorrect.": {
    "en": "Current password is incorrect.",
    "ru": "Текущий пароль неверный.",
    "kk": "Қазіргі құпиясөз қате."
  },
  "Budget achievements": {
    "en": "Budget achievements",
    "ru": "Достижения бюджета",
    "kk": "Бюджет жетістіктері"
  },
  "Achievements unlocked": {
    "en": "Achievements unlocked",
    "ru": "Открытые достижения",
    "kk": "Ашылған жетістіктер"
  },
  "First entry": {
    "en": "First entry",
    "ru": "Первая запись",
    "kk": "Алғашқы жазба"
  },
  "Record your first transaction.": {
    "en": "Record your first transaction.",
    "ru": "Добавьте первую операцию.",
    "kk": "Алғашқы операцияны тіркеңіз."
  },
  "Budget tracker": {
    "en": "Budget tracker",
    "ru": "Учёт бюджета",
    "kk": "Бюджет есебі"
  },
  "Record five transactions.": {
    "en": "Record five transactions.",
    "ru": "Добавьте пять операций.",
    "kk": "Бес операцияны тіркеңіз."
  },
  "Steady routine": {
    "en": "Steady routine",
    "ru": "Полезная привычка",
    "kk": "Тұрақты әдет"
  },
  "Record transactions on three different dates.": {
    "en": "Record transactions on three different dates.",
    "ru": "Запишите операции за три разные даты.",
    "kk": "Үш түрлі күнге операция тіркеңіз."
  },
  "Unlocked": {
    "en": "Unlocked",
    "ru": "Открыто",
    "kk": "Ашылды"
  },
  "Telegram is linked. You will receive sign-in alerts and can recover your password.": {
    "en": "Telegram is linked. You will receive sign-in alerts and can recover your password.",
    "ru": "Telegram привязан. Вы будете получать уведомления о входе и сможете восстановить пароль.",
    "kk": "Telegram байланыстырылды. Кіру туралы хабарламалар келеді және құпиясөзді қалпына келтіре аласыз."
  }
});
  Object.assign(dictionary, {
  "Savings goals": {
    "en": "Savings goals",
    "ru": "Цели накоплений",
    "kk": "Жинақ мақсаттары"
  },
  "Set a goal, for example a car or a trip to Dubai, and watch the progress grow.": {
    "en": "Set a goal, for example a car or a trip to Dubai, and watch the progress grow.",
    "ru": "Поставьте цель, например машина или поездка в Дубай, и следите за прогрессом.",
    "kk": "Мақсат қойыңыз, мысалы көлік немесе Дубайға сапар, және прогресті бақылаңыз."
  },
  "Goal": {
    "en": "Goal",
    "ru": "Цель",
    "kk": "Мақсат"
  },
  "For example, Car, Trip to Dubai": {
    "en": "For example, Car, Trip to Dubai",
    "ru": "Например: Машина, Поездка в Дубай",
    "kk": "Мысалы: Көлік, Дубайға сапар"
  },
  "Target, ₸": {
    "en": "Target, ₸",
    "ru": "Сумма цели, ₸",
    "kk": "Мақсат сомасы, ₸"
  },
  "For example, 5000000": {
    "en": "For example, 5000000",
    "ru": "Например, 5000000",
    "kk": "Мысалы, 5000000"
  },
  "Deadline": {
    "en": "Deadline",
    "ru": "Срок",
    "kk": "Мерзімі"
  },
  "Icon": {
    "en": "Icon",
    "ru": "Иконка",
    "kk": "Белгі"
  },
  "Car": {
    "en": "Car",
    "ru": "Машина",
    "kk": "Көлік"
  },
  "Trip": {
    "en": "Trip",
    "ru": "Поездка",
    "kk": "Сапар"
  },
  "Home": {
    "en": "Home",
    "ru": "Дом",
    "kk": "Үй"
  },
  "Gadget": {
    "en": "Gadget",
    "ru": "Техника",
    "kk": "Техника"
  },
  "Gift": {
    "en": "Gift",
    "ru": "Подарок",
    "kk": "Сыйлық"
  },
  "Add goal": {
    "en": "Add goal",
    "ru": "Добавить цель",
    "kk": "Мақсат қосу"
  },
  "Goal added": {
    "en": "Goal added",
    "ru": "Цель добавлена",
    "kk": "Мақсат қосылды"
  },
  "No goals yet": {
    "en": "No goals yet",
    "ru": "Целей пока нет",
    "kk": "Әзірге мақсат жоқ"
  },
  "Add your first savings goal above.": {
    "en": "Add your first savings goal above.",
    "ru": "Добавьте первую цель накоплений выше.",
    "kk": "Жоғарыда алғашқы жинақ мақсатын қосыңыз."
  },
  "Goal reached!": {
    "en": "Goal reached!",
    "ru": "Цель достигнута!",
    "kk": "Мақсатқа жетілді!"
  },
  "{amount} left": {
    "en": "{amount} left",
    "ru": "Осталось {amount}",
    "kk": "Қалды {amount}"
  },
  "Deadline passed": {
    "en": "Deadline passed",
    "ru": "Срок истёк",
    "kk": "Мерзімі өтті"
  },
  "Deadline {date} · save about {amount} per month": {
    "en": "Deadline {date} · save about {amount} per month",
    "ru": "Срок {date} · откладывайте около {amount} в месяц",
    "kk": "Мерзімі {date} · айына шамамен {amount} жинаңыз"
  },
  "Add savings": {
    "en": "Add savings",
    "ru": "Пополнить",
    "kk": "Толықтыру"
  },
  "Delete goal": {
    "en": "Delete goal",
    "ru": "Удалить цель",
    "kk": "Мақсатты жою"
  },
  "Delete this goal?": {
    "en": "Delete this goal?",
    "ru": "Удалить эту цель?",
    "kk": "Осы мақсатты жою керек пе?"
  },
  "Trash": {
    "en": "Trash",
    "ru": "Корзина",
    "kk": "Себет"
  },
  "Deleted transactions are kept here. Restore them or delete them forever.": {
    "en": "Deleted transactions are kept here. Restore them or delete them forever.",
    "ru": "Здесь хранятся удалённые операции. Их можно восстановить или удалить навсегда.",
    "kk": "Жойылған операциялар осында сақталады. Оларды қалпына келтіруге немесе біржола жоюға болады."
  },
  "Trash is empty": {
    "en": "Trash is empty",
    "ru": "Корзина пуста",
    "kk": "Себет бос"
  },
  "Deleted transactions will appear here.": {
    "en": "Deleted transactions will appear here.",
    "ru": "Удалённые операции появятся здесь.",
    "kk": "Жойылған операциялар осында көрінеді."
  },
  "Restore": {
    "en": "Restore",
    "ru": "Восстановить",
    "kk": "Қалпына келтіру"
  },
  "Delete forever": {
    "en": "Delete forever",
    "ru": "Удалить навсегда",
    "kk": "Біржола жою"
  },
  "Empty trash": {
    "en": "Empty trash",
    "ru": "Очистить корзину",
    "kk": "Себетті тазалау"
  },
  "Move to trash": {
    "en": "Move to trash",
    "ru": "Переместить в корзину",
    "kk": "Себетке жіберу"
  },
  "Delete this transaction forever? This cannot be undone.": {
    "en": "Delete this transaction forever? This cannot be undone.",
    "ru": "Удалить эту операцию навсегда? Это нельзя отменить.",
    "kk": "Бұл операцияны біржола жою керек пе? Мұны қайтару мүмкін емес."
  },
  "Delete everything in the trash forever? This cannot be undone.": {
    "en": "Delete everything in the trash forever? This cannot be undone.",
    "ru": "Удалить всё из корзины навсегда? Это нельзя отменить.",
    "kk": "Себеттегінің бәрін біржола жою керек пе? Мұны қайтару мүмкін емес."
  },
  "Transaction not found in trash.": {
    "en": "Transaction not found in trash.",
    "ru": "Операция не найдена в корзине.",
    "kk": "Операция себетте табылмады."
  },
  "Goal name must contain 1 to 60 characters.": {
    "en": "Goal name must contain 1 to 60 characters.",
    "ru": "Название цели должно содержать от 1 до 60 символов.",
    "kk": "Мақсат атауы 1–60 таңбадан тұруы керек."
  },
  "Choose a goal icon from the list.": {
    "en": "Choose a goal icon from the list.",
    "ru": "Выберите иконку цели из списка.",
    "kk": "Тізімнен мақсат белгісін таңдаңыз."
  },
  "Goal not found.": {
    "en": "Goal not found.",
    "ru": "Цель не найдена.",
    "kk": "Мақсат табылмады."
  },
  "You can only change your own goals.": {
    "en": "You can only change your own goals.",
    "ru": "Можно менять только свои цели.",
    "kk": "Тек өз мақсаттарыңызды өзгерте аласыз."
  }
});
  Object.assign(dictionary, {
    "Added by": {"en": "Added by", "ru": "Добавил(а)", "kk": "Қосқан"},
    "Choose two different months.": {"en": "Choose two different months.", "ru": "Выберите два разных месяца.", "kk": "Екі түрлі айды таңдаңыз."},
    "Code expires in": {"en": "Code expires in", "ru": "Код действует ещё", "kk": "Кодтың жарамдылық уақыты"},
    "The recovery code expired. Request a new code.": {"en": "The recovery code expired. Request a new code.", "ru": "Срок действия кода истёк. Запросите новый код.", "kk": "Кодтың мерзімі аяқталды. Жаңа код сұратыңыз."},
    "Cancel": {"en": "Cancel", "ru": "Отмена", "kk": "Бас тарту"},
    "Remove limit": {"en": "Remove limit", "ru": "Удалить лимит", "kk": "Шекті жою"},
    "Family spending in {month}": {"en": "Family spending in {month}", "ru": "Расходы семьи · {month}", "kk": "Отбасы шығыны · {month}"},
    "Your spending in {month}": {"en": "Your spending in {month}", "ru": "Ваши расходы · {month}", "kk": "Сіздің шығыныңыз · {month}"},
    "Remaining: {amount}": {"en": "Remaining: {amount}", "ru": "Осталось: {amount}", "kk": "Қалды: {amount}"},
    "Over limit by {amount}": {"en": "Over limit by {amount}", "ru": "Лимит превышен на {amount}", "kk": "Шектен {amount} артық жұмсалды"},
    "Spending limit reached.": {"en": "Spending limit reached.", "ru": "Лимит расходов исчерпан.", "kk": "Шығыс шегіне жеттіңіз."},
    "Close to the limit. Remaining: {amount}": {"en": "Close to the limit. Remaining: {amount}", "ru": "Вы близки к лимиту. Осталось {amount}", "kk": "Шекке жақындадыңыз. {amount} қалды"},
    "{spent} spent of {limit}": {"en": "{spent} spent of {limit}", "ru": "Потрачено {spent} из {limit}", "kk": "{limit} шегінен {spent} жұмсалды"},
    "Spending limit removed.": {"en": "Spending limit removed.", "ru": "Лимит удалён.", "kk": "Шығыс шегі жойылды."},
    "Could not load spending limits.": {"en": "Could not load spending limits.", "ru": "Не удалось загрузить лимиты.", "kk": "Шығыс шектерін жүктеу мүмкін болмады."},
    "Could not remove spending limit.": {"en": "Could not remove spending limit.", "ru": "Не удалось удалить лимит.", "kk": "Шығыс шегін жою мүмкін болмады."},
    "Enter a spending limit greater than zero.": {"en": "Enter a spending limit greater than zero.", "ru": "Введите сумму лимита больше нуля.", "kk": "Нөлден үлкен шығыс шегін енгізіңіз."},
    "Expense blocked. This would exceed the monthly family limit for this category.": {"en": "Expense blocked. This would exceed the monthly family limit for this category.", "ru": "Расход заблокирован. Он превысит месячный лимит семьи по этой категории.", "kk": "Шығыс бұғатталды. Бұл операция санат бойынша отбасының айлық лимитінен асырады."},
    "This category already has a limit. Remove it with your password to set a new one.": {"en": "This category already has a limit. Remove it with your password to set a new one.", "ru": "Для этой категории уже есть лимит. Чтобы установить новый, удалите текущий с подтверждением пароля.", "kk": "Бұл санатта лимит бар. Жаңа лимит қою үшін ағымдағы лимитті құпиясөзбен жойыңыз."},
    "Monthly category limits apply to the whole family. Expenses that would exceed a limit are blocked.": {"en": "Monthly category limits apply to the whole family. Expenses that would exceed a limit are blocked.", "ru": "Месячные лимиты по категориям действуют для всей семьи. Расходы сверх лимита блокируются.", "kk": "Санаттардың айлық лимиттері бүкіл отбасыға ортақ. Лимиттен асыратын шығыстар бұғатталады."},
    "Every expense category already has a limit.": {"en": "Every expense category already has a limit.", "ru": "Для всех категорий расходов уже установлены лимиты.", "kk": "Барлық шығыс санатына лимит қойылған."},
    "Unlink Telegram": {"en": "Unlink Telegram", "ru": "Отвязать Telegram", "kk": "Telegram-ды ажырату"},
    "Telegram unlinked.": {"en": "Telegram unlinked.", "ru": "Telegram отвязан.", "kk": "Telegram ажыратылды."},
    "Could not unlink Telegram.": {"en": "Could not unlink Telegram.", "ru": "Не удалось отвязать Telegram.", "kk": "Telegram-ды ажырату мүмкін болмады."},
    "Turn off 2FA before unlinking Telegram.": {"en": "Turn off 2FA before unlinking Telegram.", "ru": "Чтобы отвязать Telegram, сначала отключите 2FA.", "kk": "Telegram-ды ажырату үшін алдымен 2FA-ны өшіріңіз."},
    "This turns off Telegram sign-in alerts and password recovery.": {"en": "This turns off Telegram sign-in alerts and password recovery.", "ru": "После отвязки уведомления о входе и восстановление пароля через Telegram отключатся.", "kk": "Ажыратқаннан кейін Telegram арқылы кіру хабарламалары мен құпиясөзді қалпына келтіру өшеді."},
  });
  const titleSource = document.title;
  Object.assign(dictionary, {
    'Transaction history': {en:'Transaction history', ru:'История операции', kk:'Операция тарихы'},
    'History': {en:'History', ru:'История', kk:'Тарих'},
    'New': {en:'New', ru:'Новая', kk:'Жаңа'},
    'Edited': {en:'Edited', ru:'Изменена', kk:'Өңделген'},
    'Edited by': {en:'Edited by', ru:'Изменил(а)', kk:'Өзгерткен'},
    'Transaction already saved': {en:'Transaction already saved', ru:'Такая операция уже сохранена', kk:'Бұл операция бұрын сақталған'},
    'Close': {en:'Close', ru:'Закрыть', kk:'Жабу'},
  });
  let language = 'en';
  let theme = 'light';
  try {
    const savedLanguage = localStorage.getItem('budget-language');
    const savedTheme = localStorage.getItem('budget-theme');
    if (['en','ru','kk'].includes(savedLanguage)) language = savedLanguage;
    if (['light','dark'].includes(savedTheme)) theme = savedTheme;
  } catch (_) {}
  const locale = () => ({en:'en-US', ru:'ru-RU', kk:'kk-KZ'}[language]);
  const t = value => dictionary[value]?.[language] || value;
  const originals = new WeakMap();
  function updateText(node) {
    if (!node.parentElement || node.parentElement.closest('script, style, [translate="no"], #account-name, #avatar')) return;
    const text = node.nodeValue;
    let info = originals.get(node);
    if (!info || info.rendered !== text) {
      const trimmed = text.trim();
      if (!dictionary[trimmed]) return;
      info = {source: trimmed, prefix: text.slice(0, text.indexOf(trimmed)), suffix: text.slice(text.indexOf(trimmed) + trimmed.length)};
    }
    const next = info.prefix + t(info.source) + info.suffix;
    info.rendered = next; originals.set(node, info);
    if (text !== next) node.nodeValue = next;
  }
  const attributeSources = new WeakMap();
  function updateAttributes(element) {
    if (element.closest('[translate="no"]')) return;
    let sources = attributeSources.get(element) || {};
    for (const name of ['placeholder','title','aria-label']) {
      const value = element.getAttribute(name);
      if (!value) continue;
      let info = sources[name];
      if (!info || info.rendered !== value) {
        if (!dictionary[value]) continue;
        info = {source:value};
      }
      info.rendered = t(info.source); sources[name] = info;
      if (value !== info.rendered) element.setAttribute(name, info.rendered);
    }
    attributeSources.set(element, sources);
  }
  function translate(root = document.body) {
    if (!root) return;
    if (root.nodeType === Node.TEXT_NODE) { updateText(root); return; }
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    updateAttributes(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) updateText(node);
    root.querySelectorAll('[placeholder], [title], [aria-label]').forEach(updateAttributes);
  }
  function apply() {
    document.title = t(titleSource);
    document.documentElement.lang = language;
    document.documentElement.dataset.theme = theme;
    translate();
  }
  window.BudgetUI = {t, locale, translate};
  apply();
  document.addEventListener('DOMContentLoaded', () => {
    const toolbar = document.createElement('div'); toolbar.className = 'preferences';
    const languageLabel = document.createElement('label');
    languageLabel.className = 'preference-control';
    const languageIcon = document.createElement('span'); languageIcon.className = 'preference-icon';
    languageIcon.setAttribute('aria-hidden', 'true'); languageIcon.textContent = '🌐';
    languageLabel.append(languageIcon);
    const select = document.createElement('select'); select.id = 'language-select';
    select.setAttribute('aria-label', 'Language');
    for (const [value,label] of [['en','English'],['ru','Русский'],['kk','Қазақша']]) select.add(new Option(label,value));
    select.value = language; languageLabel.append(select);
    const themeButton = document.createElement('button'); themeButton.id = 'theme-toggle';
    themeButton.type = 'button'; themeButton.className = 'preference-control theme-button';
    const syncTheme = () => {
      themeButton.textContent = theme === 'light' ? '☾' : '☀';
      themeButton.setAttribute('aria-label', theme === 'light' ? 'Dark theme' : 'Light theme');
      themeButton.title = themeButton.getAttribute('aria-label');
      themeButton.setAttribute('aria-pressed', String(theme === 'dark'));
    };
    syncTheme(); toolbar.append(languageLabel,themeButton);
    document.querySelector('header').after(toolbar);
    select.addEventListener('change', () => {
      language = select.value; try { localStorage.setItem('budget-language',language); } catch (_) {}
      apply(); window.dispatchEvent(new Event('budget-language'));
    });
    themeButton.addEventListener('click', () => {
      theme = theme === 'light' ? 'dark' : 'light';
      try { localStorage.setItem('budget-theme',theme); } catch (_) {}
      syncTheme(); apply();
    });
    const observer = new MutationObserver(records => {
      for (const record of records) {
        if (record.type === 'characterData') updateText(record.target);
        else if (record.type === 'attributes') updateAttributes(record.target);
        else record.addedNodes.forEach(node => translate(node));
      }
    });
    apply();
    observer.observe(document.body, {subtree:true, childList:true, characterData:true, attributes:true, attributeFilter:['placeholder','title','aria-label']});
  });
})();
