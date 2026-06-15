# -*- coding: utf-8 -*-
"""
Product catalog controller for EzyDealer (company admin only).
"""
from odoo import http, _
from odoo.http import request

from . import helpers


class EzyDealerProductController(http.Controller):

    @http.route(['/my/products'], type='http', auth='user', website=True)
    def products_list(self, page=1, search=None, **kw):
        helpers._require_role('company')
        Product = request.env['ezy.dealer.product']
        domain = [('active', '=', True)]
        if search:
            domain += ['|', ('name', 'ilike', search),
                       ('default_code', 'ilike', search)]

        products, pager = helpers._paginate(
            Product, domain, '/my/products', page,
        )
        return request.render('ezy_dealer.ezy_dealer_products_list', {
            'products': products, 'search': search,
            'pager': pager, 'page_title': _('Product Management'),
        })

    @http.route(['/my/products/new'], type='http', auth='user', website=True)
    def product_new(self, **kw):
        helpers._require_role('company')
        return request.render('ezy_dealer.ezy_dealer_product_form', {
            'product': None,
            'categories': request.env['product.category'].search([]),
            'page_title': _('New Product'),
        })

    @http.route(['/my/products/submit'], type='http', auth='user',
                website=True, methods=['POST'])
    def product_submit(self, **kw):
        helpers._require_role('company')
        Product = request.env['ezy.dealer.product']
        product_id = kw.get('product_id')

        vals = {
            'name': kw.get('name', '').strip(),
            'default_code': kw.get('default_code', '').strip() or False,
            'description': kw.get('description', '').strip() or False,
            'list_price': float(kw.get('list_price', 0) or 0),
            'cost_price': float(kw.get('cost_price', 0) or 0),
        }
        category = kw.get('category_id')
        if category and category != '0':
            vals['category_id'] = int(category)

        if product_id and product_id != '0':
            product = Product.browse(int(product_id))
            product.write(vals)
            return request.redirect(
                f'/my/products/{product.id}?updated=1'
            )
        product = Product.create(vals)
        return request.redirect('/my/products?created=1')

    @http.route(['/my/products/<int:product_id>'], type='http',
                auth='user', website=True)
    def product_detail(self, product_id, **kw):
        helpers._require_role('company')
        product = request.env['ezy.dealer.product'].browse(product_id)
        return request.render('ezy_dealer.ezy_dealer_product_form', {
            'product': product,
            'categories': request.env['product.category'].search([]),
            'page_title': _('Edit Product'),
        })

    @http.route(['/my/products/<int:product_id>/delete'], type='http',
                auth='user', website=True, methods=['POST'])
    def product_delete(self, product_id, **kw):
        helpers._require_role('company')
        request.env['ezy.dealer.product'].browse(product_id).unlink()
        return request.redirect('/my/products?deleted=1')
