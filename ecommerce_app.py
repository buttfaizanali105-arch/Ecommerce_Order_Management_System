"""E-Commerce Order Management System - Python Tkinter + SQLite desktop app."""
import tkinter as tk
from tkinter import ttk, messagebox
import re
import database as db

BG = "#eef2f7"
NAVY = "#17365d"
BLUE = "#2463a6"

class EcommerceApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("E-Commerce Order Management System")
        self.geometry("1120x720")
        self.minsize(960, 620)
        self.configure(bg=BG)
        self.user = None
        self.role = None
        self.cart_tree = None
        self.show_welcome()

    def clear(self):
        for child in self.winfo_children(): child.destroy()

    def header(self, title, subtitle="Desktop Order Processing & Inventory Management"):
        top = tk.Frame(self, bg=NAVY, padx=22, pady=16)
        top.pack(fill="x")
        tk.Label(top, text=title, bg=NAVY, fg="white", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(top, text=subtitle, bg=NAVY, fg="#d9e7f5", font=("Segoe UI", 10)).pack(anchor="w", pady=(3,0))

    def button(self, parent, text, command, color=BLUE):
        return tk.Button(parent, text=text, command=command, bg=color, fg="white", activebackground=NAVY,
                         activeforeground="white", relief="flat", padx=13, pady=8, cursor="hand2",
                         font=("Segoe UI", 10, "bold"))

    def field(self, parent, label, show=None):
        box = tk.Frame(parent, bg=parent.cget("bg"))
        box.pack(fill="x", pady=6)
        tk.Label(box, text=label, bg=parent.cget("bg"), fg="#263445", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ent = ttk.Entry(box, show=show)
        ent.pack(fill="x", ipady=6, pady=(4,0))
        return ent

    def show_welcome(self):
        self.clear(); self.header("E-Commerce Order Management System", "Customer shopping portal and administrator console")
        card = tk.Frame(self, bg="white", padx=45, pady=35, highlightbackground="#d5deea", highlightthickness=1)
        card.place(relx=.5, rely=.52, anchor="center", width=470)
        tk.Label(card, text="Welcome", bg="white", fg=NAVY, font=("Segoe UI", 24, "bold")).pack(pady=(0,8))
        tk.Label(card, text="Manage products, shopping carts and customer orders.", bg="white", fg="#586779", wraplength=360).pack(pady=(0,25))
        self.button(card, "Customer Login", self.customer_login, BLUE).pack(fill="x", pady=6)
        self.button(card, "Create Customer Account", self.register, "#27805b").pack(fill="x", pady=6)
        self.button(card, "Administrator Login", self.admin_login, "#596579").pack(fill="x", pady=6)
        tk.Label(card, text="Demo admin: admin  |  Password: admin123", bg="white", fg="#7b8794", font=("Segoe UI", 9)).pack(pady=(18,0))

    def auth_window(self, title, fields, submit, back=True):
        self.clear(); self.header(title)
        card = tk.Frame(self, bg="white", padx=35, pady=28, highlightbackground="#d5deea", highlightthickness=1)
        card.place(relx=.5, rely=.52, anchor="center", width=430)
        entries = {}
        for label, key, secret in fields:
            entries[key] = self.field(card, label, "*" if secret else None)
        self.button(card, "Continue", lambda: submit(entries), "#27805b").pack(fill="x", pady=(18,6))
        if back: self.button(card, "Back", self.show_welcome, "#687789").pack(fill="x")
        next(iter(entries.values())).focus_set()

    def customer_login(self):
        self.auth_window("Customer Login", [("Email address","email",False),("Password","password",True)], self.do_customer_login)

    def do_customer_login(self, e):
        user = db.login_customer(e["email"].get(), e["password"].get())
        if not user: messagebox.showerror("Login failed", "Email or password is incorrect."); return
        self.user, self.role = user, "customer"; self.customer_home()

    def admin_login(self):
        self.auth_window("Administrator Login", [("Username","username",False),("Password","password",True)], self.do_admin_login)

    def do_admin_login(self, e):
        user = db.login_admin(e["username"].get(), e["password"].get())
        if not user: messagebox.showerror("Login failed", "Username or password is incorrect."); return
        self.user, self.role = user, "admin"; self.admin_home()

    def register(self):
        self.auth_window("Create Customer Account", [("Full name","name",False),("Email address","email",False),("Password (at least 6 characters)","password",True)], self.do_register)

    def do_register(self, e):
        name, email, password = e["name"].get().strip(), e["email"].get().strip(), e["password"].get()
        if not name or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(password)<6:
            messagebox.showwarning("Check details", "Enter your name, a valid email, and a password of at least 6 characters."); return
        try:
            user = db.register_customer(name,email,password)
            self.user = dict(user); self.role="customer"; messagebox.showinfo("Success", "Your account has been created."); self.customer_home()
        except Exception as ex: messagebox.showerror("Registration failed", f"This email may already be registered.\n\n{ex}")

    def page(self, title, subtitle, nav):
        self.clear(); self.header(title, subtitle)
        bar=tk.Frame(self,bg="white",padx=12,pady=8); bar.pack(fill="x")
        for label,cmd in nav: self.button(bar,label,cmd,"#53677d").pack(side="left",padx=4)
        self.button(bar,"Logout",self.logout,"#a94442").pack(side="right",padx=4)
        self.content=tk.Frame(self,bg=BG,padx=18,pady=16); self.content.pack(fill="both",expand=True)

    def logout(self): self.user=None; self.role=None; self.show_welcome()

    def customer_home(self):
        self.page(f"Hello, {self.user['full_name']}","Customer area • Browse products, manage your cart and track orders",
                  [("Products",self.customer_products),("My Cart",self.customer_cart),("My Orders",self.my_orders)])
        tk.Label(self.content,text="Start shopping",bg=BG,fg=NAVY,font=("Segoe UI",22,"bold")).pack(anchor="w",pady=8)
        tk.Label(self.content,text="Browse the catalogue, add items to your cart, then confirm checkout.",bg=BG,fg="#536273",font=("Segoe UI",12)).pack(anchor="w")
        self.customer_products()

    def make_tree(self,parent,columns,headings,height=14):
        wrap=tk.Frame(parent,bg="white"); wrap.pack(fill="both",expand=True,pady=8)
        tree=ttk.Treeview(wrap,columns=columns,show="headings",height=height)
        for col,heading,width in headings:
            tree.heading(col,text=heading); tree.column(col,width=width,anchor="w")
        vs=ttk.Scrollbar(wrap,orient="vertical",command=tree.yview); tree.configure(yscrollcommand=vs.set)
        tree.pack(side="left",fill="both",expand=True); vs.pack(side="right",fill="y")
        return tree

    def customer_products(self):
        self.page("Product Catalogue","Search products by product name or category",
                  [("Products",self.customer_products),("My Cart",self.customer_cart),("My Orders",self.my_orders)])
        row=tk.Frame(self.content,bg=BG); row.pack(fill="x")
        search=ttk.Entry(row,width=42); search.pack(side="left",ipady=6)
        tree=self.make_tree(self.content,("id","name","category","description","price","stock"),
             [("id","ID",55),("name","Product",180),("category","Category",130),("description","Description",300),("price","Price (Rs.)",100),("stock","Available",90)])
        def load():
            tree.delete(*tree.get_children())
            for p in db.list_products(search.get()): tree.insert("","end",values=(p["product_id"],p["product_name"],p["category_name"],p["description"],f"{p['unit_price']:.2f}",p["stock_quantity"]))
        self.button(row,"Search",load).pack(side="left",padx=8); self.button(row,"Show All",lambda:(search.delete(0,"end"),load()),"#65788b").pack(side="left")
        load()
        actions=tk.Frame(self.content,bg=BG); actions.pack(fill="x")
        qty=ttk.Spinbox(actions,from_=1,to=999,width=7); qty.set(1); qty.pack(side="left",padx=5)
        def add():
            selected=tree.selection()
            if not selected: messagebox.showwarning("Select product","Select a product first."); return
            try: db.add_to_cart(self.user["customer_id"],int(tree.item(selected[0],"values")[0]),int(qty.get())); messagebox.showinfo("Cart","Product added to your cart.")
            except Exception as ex: messagebox.showerror("Cannot add item",str(ex))
        self.button(actions,"Add Selected Product to Cart",add,"#27805b").pack(side="left",padx=5)

    def customer_cart(self):
        self.page("Shopping Cart","Review quantities and order subtotal before checkout",
                  [("Products",self.customer_products),("My Cart",self.customer_cart),("My Orders",self.my_orders)])
        tree=self.make_tree(self.content,("cartid","product","price","qty","subtotal","stock"),[("cartid","Cart ID",70),("product","Product",260),("price","Unit Price",120),("qty","Quantity",90),("subtotal","Subtotal",130),("stock","Available",100)])
        def load():
            tree.delete(*tree.get_children()); items=db.get_cart(self.user["customer_id"])
            for x in items: tree.insert("","end",values=(x["cart_item_id"],x["product_name"],f"{x['unit_price']:.2f}",x["quantity"],f"{x['subtotal']:.2f}",x["stock_quantity"]))
            total=sum(x["subtotal"] for x in items); total_label.config(text=f"Cart total: Rs. {total:,.2f}")
        total_label=tk.Label(self.content,text="Cart total: Rs. 0.00",bg=BG,fg=NAVY,font=("Segoe UI",15,"bold")); total_label.pack(anchor="e",pady=6)
        row=tk.Frame(self.content,bg=BG); row.pack(fill="x")
        qty=ttk.Spinbox(row,from_=1,to=999,width=8); qty.set(1); qty.pack(side="left",padx=4)
        def selected_id():
            sel=tree.selection()
            if not sel: raise ValueError("Select a cart item first.")
            return int(tree.item(sel[0],"values")[0])
        def update():
            try: db.update_cart_item(self.user["customer_id"],selected_id(),int(qty.get())); load()
            except Exception as ex: messagebox.showerror("Cart",str(ex))
        def remove():
            try: db.remove_cart_item(self.user["customer_id"],selected_id()); load()
            except Exception as ex: messagebox.showerror("Cart",str(ex))
        self.button(row,"Update Selected Quantity",update).pack(side="left",padx=4)
        self.button(row,"Remove Selected",remove,"#a94442").pack(side="left",padx=4)
        self.button(row,"Checkout",lambda:self.checkout(load),"#27805b").pack(side="right",padx=4)
        load()

    def checkout(self, refresh):
        items=db.get_cart(self.user["customer_id"])
        if not items: messagebox.showwarning("Empty cart","Add products before checkout."); return
        win=tk.Toplevel(self); win.title("Checkout"); win.geometry("390x300"); win.configure(bg="white"); win.transient(self); win.grab_set()
        total=sum(x["subtotal"] for x in items)
        tk.Label(win,text="Confirm Your Order",bg="white",fg=NAVY,font=("Segoe UI",17,"bold")).pack(pady=18)
        tk.Label(win,text=f"Items: {sum(x['quantity'] for x in items)}\nOrder total: Rs. {total:,.2f}",bg="white",font=("Segoe UI",12)).pack(pady=8)
        tk.Label(win,text="Payment method",bg="white").pack(pady=(10,3))
        method=ttk.Combobox(win,values=["Cash on Delivery","Bank Transfer (Demo)","Card (Demo)"],state="readonly"); method.current(0); method.pack(fill="x",padx=35)
        tk.Label(win,text="Demo payment methods only; no real payment is taken.",bg="white",fg="#9a5b16",wraplength=320).pack(pady=10)
        def confirm():
            try:
                oid,amount=db.checkout(self.user["customer_id"],method.get()); win.destroy(); refresh()
                messagebox.showinfo("Order placed",f"Your order #{oid} has been placed.\nTotal: Rs. {amount:,.2f}\nYou can track it under My Orders.")
            except Exception as ex: messagebox.showerror("Checkout failed",str(ex))
        self.button(win,"Confirm Order",confirm,"#27805b").pack(pady=12)

    def my_orders(self):
        self.page("My Orders","View your order history and current processing status",
                  [("Products",self.customer_products),("My Cart",self.customer_cart),("My Orders",self.my_orders)])
        tree=self.make_tree(self.content,("id","date","total","status","method","payment"),[("id","Order #",75),("date","Date",180),("total","Total (Rs.)",130),("status","Order Status",130),("method","Payment Method",170),("payment","Payment Status",160)])
        for o in db.customer_orders(self.user["customer_id"]): tree.insert("","end",values=(o["order_id"],o["order_date"],f"{o['total_amount']:.2f}",o["order_status"],o["payment_method"],o["payment_status"]))
        def details():
            sel=tree.selection()
            if not sel: messagebox.showwarning("Select order","Select an order first."); return
            oid=int(tree.item(sel[0],"values")[0]); rows=db.order_details(oid)
            text="\n".join(f"{r['product_name']}  x{r['quantity']}  @ Rs. {r['unit_price']:.2f}  = Rs. {r['subtotal']:.2f}" for r in rows)
            messagebox.showinfo(f"Order #{oid} items",text or "No items found.")
        self.button(self.content,"View Selected Order Items",details).pack(anchor="e")

    def admin_home(self):
        self.page("Administrator Dashboard","Manage catalogue, inventory, customer orders and order status",
                  [("Dashboard",self.admin_home),("Products",self.admin_products),("Orders",self.admin_orders_page)])
        stats=db.dashboard_stats()
        grid=tk.Frame(self.content,bg=BG); grid.pack(fill="x",pady=10)
        for label,key in [("Customers","customers"),("Products","products"),("Orders","orders"),("Low Stock (<5)","low_stock")]:
            box=tk.Frame(grid,bg="white",padx=22,pady=20,highlightbackground="#d5deea",highlightthickness=1); box.pack(side="left",fill="x",expand=True,padx=6)
            tk.Label(box,text=str(stats[key]),bg="white",fg=NAVY,font=("Segoe UI",22,"bold")).pack()
            tk.Label(box,text=label,bg="white",fg="#657487").pack()
        tk.Label(self.content,text=f"Recorded order revenue: Rs. {stats['revenue']:,.2f}",bg=BG,fg="#27805b",font=("Segoe UI",16,"bold")).pack(anchor="w",pady=20)
        tk.Label(self.content,text="Use Products to maintain the catalogue and Orders to review customer orders.",bg=BG,fg="#536273").pack(anchor="w")

    def admin_products(self):
        self.page("Product Management","Add, edit, search and remove catalogue products",
                  [("Dashboard",self.admin_home),("Products",self.admin_products),("Orders",self.admin_orders_page)])
        form=tk.LabelFrame(self.content,text="Product details",bg=BG,padx=10,pady=8); form.pack(fill="x")
        fields={}
        for label,key in [("Product name","name"),("Description","description"),("Unit price (Rs.)","price"),("Stock quantity","stock")]:
            tk.Label(form,text=label,bg=BG).pack(side="left",padx=(5,2)); ent=ttk.Entry(form,width=17); ent.pack(side="left",padx=3,ipady=4); fields[key]=ent
        cats=db.list_categories(); cat_map={c["category_name"]:c["category_id"] for c in cats}
        tk.Label(form,text="Category",bg=BG).pack(side="left",padx=4)
        cat=ttk.Combobox(form,values=list(cat_map),state="readonly",width=16); cat.pack(side="left",padx=3)
        if cats: cat.current(0)
        tree=self.make_tree(self.content,("id","name","category","description","price","stock"),[("id","ID",55),("name","Product",170),("category","Category",130),("description","Description",280),("price","Price",100),("stock","Stock",80)],10)
        selected={"id":None}
        def load():
            tree.delete(*tree.get_children())
            for p in db.list_products(): tree.insert("","end",values=(p["product_id"],p["product_name"],p["category_name"],p["description"],p["unit_price"],p["stock_quantity"]))
        def clear():
            selected["id"]=None
            for ent in fields.values(): ent.delete(0,"end")
            if cats: cat.current(0)
        def choose(_=None):
            sel=tree.selection()
            if not sel:return
            v=tree.item(sel[0],"values"); selected["id"]=int(v[0])
            for key,val in zip(("name","description","price","stock"),(v[1],v[3],v[4],v[5])): fields[key].delete(0,"end"); fields[key].insert(0,val)
            cat.set(v[2])
        tree.bind("<<TreeviewSelect>>",choose)
        def save():
            try:
                name=fields["name"].get().strip(); price=float(fields["price"].get()); stock=int(fields["stock"].get())
                if not name or not cat.get() or price<0 or stock<0: raise ValueError("Enter valid product details.")
                db.save_product(selected["id"],cat_map[cat.get()],name,fields["description"].get().strip(),price,stock); load(); clear(); messagebox.showinfo("Saved","Product record saved.")
            except Exception as ex: messagebox.showerror("Invalid product",str(ex))
        def delete():
            if not selected["id"]: messagebox.showwarning("Select product","Select a product first."); return
            if messagebox.askyesno("Confirm","Delete this product? Existing order history may prevent deletion."):
                try: db.delete_product(selected["id"]); load(); clear()
                except Exception as ex: messagebox.showerror("Cannot delete",str(ex))
        actions=tk.Frame(self.content,bg=BG); actions.pack(fill="x",pady=8)
        self.button(actions,"Save Product",save,"#27805b").pack(side="left",padx=4); self.button(actions,"Clear Form",clear,"#64748b").pack(side="left",padx=4); self.button(actions,"Delete Selected",delete,"#a94442").pack(side="left",padx=4)
        load()

    def admin_orders_page(self):
        self.page("Order Management","Review customer orders and update processing status",
                  [("Dashboard",self.admin_home),("Products",self.admin_products),("Orders",self.admin_orders_page)])
        tree=self.make_tree(self.content,("id","customer","email","date","total","status","method","payment"),
            [("id","Order #",65),("customer","Customer",140),("email","Email",180),("date","Date",150),("total","Total (Rs.)",105),("status","Status",105),("method","Payment",135),("payment","Payment Status",130)],13)
        def load():
            tree.delete(*tree.get_children())
            for o in db.admin_orders(): tree.insert("","end",values=(o["order_id"],o["full_name"],o["email"],o["order_date"],f"{o['total_amount']:.2f}",o["order_status"],o["payment_method"],o["payment_status"]))
        row=tk.Frame(self.content,bg=BG); row.pack(fill="x",pady=8)
        status=ttk.Combobox(row,values=["Pending","Confirmed","Processing","Shipped","Delivered","Cancelled"],state="readonly",width=18); status.current(0); status.pack(side="left",padx=5)
        def update():
            sel=tree.selection()
            if not sel: messagebox.showwarning("Select order","Select an order first."); return
            try: db.update_order_status(int(tree.item(sel[0],"values")[0]),status.get()); load(); messagebox.showinfo("Updated","Order status updated.")
            except Exception as ex: messagebox.showerror("Update failed",str(ex))
        def details():
            sel=tree.selection()
            if not sel: messagebox.showwarning("Select order","Select an order first."); return
            oid=int(tree.item(sel[0],"values")[0]); rows=db.order_details(oid)
            messagebox.showinfo(f"Order #{oid} items","\n".join(f"{r['product_name']} x{r['quantity']} = Rs. {r['subtotal']:.2f}" for r in rows))
        self.button(row,"Update Status",update,"#27805b").pack(side="left",padx=5); self.button(row,"View Order Items",details).pack(side="left",padx=5); self.button(row,"Refresh",load,"#64748b").pack(side="left",padx=5)
        load()

if __name__ == "__main__":
    db.init_db()
    app=EcommerceApp()
    app.mainloop()
