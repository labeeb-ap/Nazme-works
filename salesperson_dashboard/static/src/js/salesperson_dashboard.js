/** @odoo-module */

const { Component, onMounted, useState } = owl;
import { registry } from "@web/core/registry";
const rpc = require('web.rpc');
const actionRegistry = registry.category("actions");
import session from 'web.session';

export class SalespersonDashboard extends Component {
    setup() {
        this.state = useState({
            quotations: [],
            orders: [],
            allQuotations: [],
            allOrders: [],
            commissions: [],
            error: null,
            monthFilter: new Date().getMonth().toString(),
            salesPerMonth: Array(12).fill(0),
            showAllQuotations: false,
            showAllOrders: false,
            totalQuotations: 0,
            totalOrders: 0,
            orderLines: [],
            expandedRow: null,
            salespersonName: 'Guest',
            salespersonImage: '/web/static/img/placeholder.png',
            hasOperationManagerGroup: false,
            isAdmin: false
        });

        onMounted(() => {
            this.loadSalesData();
        });
    }

    getMonths() {
        return [
            { value: "0", label: "January" },
            { value: "1", label: "February" },
            { value: "2", label: "March" },
            { value: "3", label: "April" },
            { value: "4", label: "May" },
            { value: "5", label: "June" },
            { value: "6", label: "July" },
            { value: "7", label: "August" },
            { value: "8", label: "September" },
            { value: "9", label: "October" },
            { value: "10", label: "November" },
            { value: "11", label: "December" }
        ];
    }

    getStateDisplay(state) {
        switch (state) {
            case 'draft': return 'Draft';
            case 'sent': return 'Sent';
            case 'sale': return 'Accountant Approved';
            case 'done':
            case 'saleconfirm': return 'Sales Order';
            case 'operation_approved': return 'Operation Approved';
            case 'after_qc_completed':
            case 'delivery_schedule': return 'Delivery Schedule';
            case 'complete': return 'Order Complete';
            default: return state || 'Unknown';
        }
    }

  getInvoiceStatusDisplay(paymentStatus) {
    switch (paymentStatus) {
        case 'Paid':
            return { label: 'Paid', color: 'green' };
        case 'Partially Paid':
            return { label: 'Partially', color: 'orange' };
        case 'Not Paid':
            return { label: 'Not Paid', color: 'red' };
        case 'No Invoices':
            return { label: 'No Invoices', color: '' };  // no background color
        default:
            return { label: 'Unknown', color: '' };
    }
}



    getTableSum(records) {
        return records.reduce((sum, record) => sum + (record.amount_untaxed || 0), 0).toFixed(2);
    }

    async loadSalesData() {
        try {
            const userId = session.uid;
            if (!userId) {
                throw new Error("User ID not found. Please ensure you are logged in.");
            }
            const year = new Date().getFullYear();

            // Check group membership
            try {
                const isAdmin = await rpc.query({
                    model: 'res.users',
                    method: 'has_group',
                    args: ['base.group_system']
                });
                const hasOperationManager = await rpc.query({
                    model: 'res.users',
                    method: 'has_group',
                    args: ['salesperson_dashboard.sales_dashboard_admin_access']
                });
                this.state.isAdmin = isAdmin;
                this.state.hasOperationManagerGroup = hasOperationManager;
            } catch (err) {
                console.error("Error checking group membership:", err);
                this.state.isAdmin = false;
                this.state.hasOperationManagerGroup = false;
            }

            // Fetch user data
            try {
                const userData = await rpc.query({
                    model: 'res.users',
                    method: 'search_read',
                    domain: [['id', '=', userId]],
                    fields: ['name', 'image_1920']
                });

                if (userData && userData.length > 0) {
                    this.state.salespersonName = userData[0].name || 'Unknown User';
                    this.state.salespersonImage = userData[0].image_1920
                        ? `data:image/jpeg;base64,${userData[0].image_1920}`
                        : this.state.salespersonImage;
                } else {
                    console.warn("No user data found for ID:", userId);
                }
            } catch (err) {
                console.error("Error fetching user data:", err);
                this.state.error = "Failed to load user information.";
            }

            // Fetch sales per month (always for the current user)
            const salesPerMonth = [];
            for (let m = 0; m < 12; m++) {
                const start = new Date(year, m, 1).toISOString().slice(0, 10);
                const end = new Date(year, m + 1, 0).toISOString().slice(0, 10);

                try {
                    const result = await rpc.query({
                        model: 'sale.order',
                        method: 'search_read',
                        domain: [
                            ['user_id', '=', userId],
                            ['state', 'in', ['sale', 'done', 'saleconfirm', 'operation_approved', 'after_qc_completed', 'delivery_schedule', 'complete']],
                            ['date_order', '>=', start],
                            ['date_order', '<=', end]
                        ],
                        fields: ['amount_untaxed']
                    });

                    const total = result && result.length > 0
                        ? result.reduce((sum, r) => sum + (r.amount_untaxed || 0), 0)
                        : 0;
                    salesPerMonth.push(total);
                } catch (err) {
                    console.error(`Error fetching sales data for month ${m}:`, err);
                    salesPerMonth.push(0);
                }
            }
            this.state.salesPerMonth = salesPerMonth;

            // Fetch quotations and orders for selected month
            const selectedMonth = parseInt(this.state.monthFilter);
            const startDate = new Date(year, selectedMonth, 1).toISOString().slice(0, 10);
            const endDate = new Date(year, selectedMonth +1, 1).toISOString().slice(0, 10);

            // Base domain for quotations and orders
            const quotationDomain = [
                ['state', 'in', ['draft', 'sent']],
                ['date_order', '>=', startDate],
                ['date_order', '<=', endDate]
            ];
            const orderDomain = [
                ['state', 'not in', ['draft', 'sent','cancel']],
                ['date_order', '>=', startDate],
                ['date_order', '<=', endDate]
            ];
            const commission = [
                ['date_order', '>=', startDate],
                ['date_order', '<=', endDate]
            ];

            // Add user_id filter for non-Operation Managers
            if (!this.state.hasOperationManagerGroup) {
                quotationDomain.push(['user_id', '=', userId]);
                orderDomain.push(['user_id', '=', userId]);
            }

            try {
                const quotations = await rpc.query({
                    model: 'sale.order',
                    method: 'search_read',
                    domain: quotationDomain,
                    fields: ['id', 'name', 'partner_id', 'amount_untaxed', 'date_order'],
                    order: 'date_order desc'
                });
                this.state.allQuotations = quotations || [];
                this.state.quotations = quotations ? quotations.slice(0, 10) : [];
                this.state.totalQuotations = quotations ? quotations.length : 0;
            } catch (err) {
                console.error("Error fetching quotations:", err);
                this.state.allQuotations = [];
                this.state.quotations = [];
                this.state.totalQuotations = 0;
            }

            try {
                const orders = await rpc.query({
                    model: 'sale.order',
                    method: 'search_read',
                    domain: orderDomain,
                    fields: ['id', 'name', 'partner_id', 'amount_untaxed', 'date_order', 'state', 'invoice_status', 'payment_status'],
                    order: 'date_order desc'
                });
                this.state.allOrders = orders || [];
                this.state.orders = orders ? orders.slice(0, 10) : [];
                this.state.totalOrders = orders ? orders.length : 0;
            } catch (err) {
                console.error("Error fetching orders:", err);
                this.state.allOrders = [];
                this.state.orders = [];
                this.state.totalOrders = 0;
            }

            // Fetch commissions (always for the current user)
            try {
               console.log(startDate,"start date")
               console.log(endDate,"end date")
                const commissions = await rpc.query({
                    model: 'sales.commission',
                    method: 'search_read',
                    domain: [
                        ['salesperson_id', '=', userId],
                        ['start_date', '>=', startDate],
                        ['end_date', '<=', endDate]
                    ],
                    fields: [
                        'target_amount',
                        'start_date',
                        'end_date',
                        'remaining_days',
                        'achieved_amount',
                        'achieved_percentage',
                        'balance_amount',
                        'target_commission',
                        'commission_amount',
                    ],
                    order: 'end_date asc'
                });
                this.state.commissions = commissions || [];
            } catch (err) {
                console.error("Error fetching commissions:", err);
                this.state.commissions = [];
            }

            this.state.showAllQuotations = false;
            this.state.showAllOrders = false;

            setTimeout(() => this.renderSalesChart(), 100);
        } catch (error) {
            console.error("Error in loadSalesData:", error);
            this.state.error = `Failed to load sales data: ${error.message || 'Unknown error'}`;
        }
    }

    async showOrderLines(ev) {
        const orderId = parseInt(ev.currentTarget.dataset.id);
        try {
            if (this.state.expandedRow === orderId) {
                this.state.expandedRow = null;
                this.state.orderLines = [];
            } else {
                const orderLines = await rpc.query({
                    model: 'sale.order.line',
                    method: 'search_read',
                    domain: [['order_id', '=', orderId]],
                    fields: ['product_id', 'product_uom_qty', 'product_state']
                });
                this.state.orderLines = orderLines || [];
                this.state.expandedRow = orderId;
            }
        } catch (error) {
            console.error("Error loading order lines:", error);
            this.state.error = "Failed to load product details.";
        }
    }

    renderSalesChart() {
        const ctx = document.getElementById("salesChart")?.getContext("2d");
        if (!ctx) return;

        if (this.chart) {
            this.chart.destroy();
        }

        this.chart = new Chart(ctx, {
            type: "line",
            data: {
                labels: this.getMonths().map(m => m.label),
                datasets: [{
                    label: 'Sales Total (Untaxed)',
                    data: this.state.salesPerMonth,
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',  // light fill under line
borderColor: 'rgba(54, 162, 235, 1)',        // line color
borderWidth: 2,
fill: true, // optional, creates filled area under the line
tension: 0.4 // smooth curve like the first graph
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            color: 'black'
                        }
                    },
                    title: {
                        display: true,
                        text: 'Monthly Sales Overview',
                        color: 'black'
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'black'
                        },
                        ticks: {
                            color: 'black'
                        }
                    },
                    y: {
                        grid: {
                            color: 'black'
                        },
                        ticks: {
                            color: 'black'
                        }
                    }
                }
            }
        });
    }

    onFilterChange(ev) {
        this.state.monthFilter = ev.target.value;
        this.state.expandedRow = null;
        this.state.orderLines = [];
        this.loadSalesData();
    }

    onViewAllQuotations() {
        if (this.state.showAllQuotations) {
            this.state.quotations = this.state.allQuotations.slice(0, 10);
            this.state.showAllQuotations = false;
        } else {
            this.state.quotations = [...this.state.allQuotations];
            this.state.showAllQuotations = true;
        }
        this.state.expandedRow = null;
        this.state.orderLines = [];
    }

    onViewAllOrders() {
        if (this.state.showAllOrders) {
            this.state.orders = this.state.allOrders.slice(0, 10);
            this.state.showAllOrders = false;
        } else {
            this.state.orders = [...this.state.allOrders];
            this.state.showAllOrders = true;
        }
        this.state.expandedRow = null;
        this.state.orderLines = [];
    }

    onQuotationsBoxClick() {
        const selectedMonth = parseInt(this.state.monthFilter);
        const year = new Date().getFullYear();
        const startDate = new Date(year, selectedMonth, 1).toISOString().slice(0, 10);
        const endDate = new Date(year, selectedMonth + 1, 0).toISOString().slice(0, 10);

        const domain = [
            ['state', 'in', ['draft', 'sent']],
            ['date_order', '>=', startDate],
            ['date_order', '<=', endDate]
        ];

        if (!this.state.hasOperationManagerGroup) {
            domain.push(['user_id', '=', session.uid]);
        }

        this.env.services.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Draft Quotations',
            res_model: 'sale.order',
            view_mode: 'tree,form',
            views: [[false, 'tree'], [false, 'form']],
            domain: domain,
            context: { search_default_my_quotations: 1 }
        });
    }

    onOrdersBoxClick() {
        const selectedMonth = parseInt(this.state.monthFilter);
        const year = new Date().getFullYear();
        const startDate = new Date(year, selectedMonth, 1).toISOString().slice(0, 10);
        const endDate = new Date(year, selectedMonth + 1, 0).toISOString().slice(0, 10);

        const domain = [
            ['state', 'in', ['sale', 'done', 'saleconfirm', 'operation_approved', 'after_qc_completed', 'delivery_schedule', 'complete']],
            ['date_order', '>=', startDate],
            ['date_order', '<=', endDate]
        ];

        if (!this.state.hasOperationManagerGroup) {
            domain.push(['user_id', '=', session.uid]);
        }

        this.env.services.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Confirmed Sales Orders',
            res_model: 'sale.order',
            view_mode: 'tree,form',
            views: [[false, 'tree'], [false, 'form']],
            domain: domain,
            context: { search_default_my_orders: 1 }
        });
    }

    onQuotationClick(ev) {
        const quotationId = parseInt(ev.currentTarget.dataset.id);
        this.env.services.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'sale.order',
            res_id: quotationId,
            views: [[false, 'form']],
            view_mode: 'form',
            target: 'current'
        });
    }

    onOrderClick(ev) {
        const orderId = parseInt(ev.currentTarget.dataset.id);
        this.env.services.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'sale.order',
            res_id: orderId,
            views: [[false, 'form']],
            view_mode: 'form',
            target: 'current'
        });
    }
}

SalespersonDashboard.template = "SalespersonDashboard";
actionRegistry.add("salesperson_dashboard", SalespersonDashboard);