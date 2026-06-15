{
    'name': 'EzyDealer',
    'version': '1.0.0',
    'summary': 'Multi-Tenant Distribution Platform (PRM)',
    'description': """
        Multi-tenant distribution platform with Company -> Distributor -> Dealer hierarchy.
        Features: partner hierarchy, product catalog, bundles, purchase orders,
        auto-invoice generation, role-based access control.
    """,
    'license': 'LGPL-3',
    'category': 'Sales/PRM',
    'depends': ['base', 'mail', 'account', 'website', 'contacts'],
    'data': [
        'security/ezy_dealer_groups.xml',
        'security/ir.model.access.csv',
        'data/ezy_dealer_sequences.xml',
        'data/ezy_dealer_company.xml',
        'views/ezy_dealer_views.xml',
        'views/ezy_dealer_built_in_views.xml',
        'views/ezy_dealer_menus.xml',
        'views/website/menus.xml',
        'views/website/dashboard.xml',
        'views/website/products.xml',
        'views/website/orders.xml',
        'views/website/invoices.xml',
        'views/website/bundles.xml',
        'views/website/dealers.xml',
        'views/website/tickets.xml',
        'data/ezy_dealer_demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ezy_dealer/static/src/js/list_new_button.js',
        ],
        'web.assets_frontend': [
            'ezy_dealer/static/src/js/website_order_form.js',
        ],
    },
    'installable': True,
    'application': True,
}
