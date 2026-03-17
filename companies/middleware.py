from companies.models import CompanyUser


class CompanyMiddleware:
    """
    Adiciona a empresa e o vínculo do usuário autenticado ao request.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.company = None
        request.company_membership = None

        user = getattr(request, "user", None)

        if user and user.is_authenticated:
            membership = (
                CompanyUser.objects
                .select_related("company")
                .filter(user=user)
                .first()
            )

            if membership:
                request.company = membership.company
                request.company_membership = membership

        response = self.get_response(request)
        return response