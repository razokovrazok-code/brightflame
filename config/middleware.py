class DefaultLanguageMiddleware:
    """Brauzer tili (Accept-Language) e'tiborga olinmaydi: standart til — LANGUAGE_CODE (o'zbekcha).

    Foydalanuvchi tilni almashtirgichdan tanlasa, u cookie'da saqlanadi va LocaleMiddleware
    o'shani ishlatadi. LocaleMiddleware'dan OLDIN turishi kerak.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.META.pop('HTTP_ACCEPT_LANGUAGE', None)
        return self.get_response(request)
