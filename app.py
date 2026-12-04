import streamlit as st
import sqlite3, hashlib
import pandas as pd
from pathlib import Path

st.set_page_config(page_title='Apex Retail Inventory',page_icon='📦',layout='wide')
DB=Path(__file__).with_name('apex.db')
def db():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c
def init():
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,sku TEXT UNIQUE NOT NULL,name TEXT NOT NULL,cost INTEGER NOT NULL,price INTEGER NOT NULL,qty INTEGER NOT NULL DEFAULT 0 CHECK(qty>=0),reorder INTEGER NOT NULL DEFAULT 5);CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,created TEXT DEFAULT CURRENT_TIMESTAMP,username TEXT,total INTEGER);CREATE TABLE IF NOT EXISTS lines(id INTEGER PRIMARY KEY,sale_id INTEGER REFERENCES sales(id),product_id INTEGER REFERENCES products(id),qty INTEGER,price INTEGER,cost INTEGER);CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,created TEXT DEFAULT CURRENT_TIMESTAMP,product_id INTEGER REFERENCES products(id),delta INTEGER,action TEXT,username TEXT);''')
  if not c.execute('SELECT 1 FROM products').fetchone():
   c.executemany('INSERT INTO products(sku,name,cost,price,qty,reorder) VALUES(?,?,?,?,?,?)',[('APEX-001','Bounty Paper Towels',1800,2499,20,10),('APEX-002','Dishwashing Liquid',250,449,32,8),('APEX-003','Rice 5 lb',420,699,6,10),('APEX-004','Laundry Detergent',790,1199,18,7),('APEX-005','Peanut Butter',310,529,12,5)])
def query(sql,args=()):
 with db() as c:return [dict(x) for x in c.execute(sql,args)]
def receive(pid,delta,user):
 if delta==0:raise ValueError('Quantity change cannot be zero')
 with db() as c:
  p=c.execute('SELECT qty FROM products WHERE id=?',(pid,)).fetchone()
  if not p or p['qty']+delta<0:raise ValueError('Insufficient inventory for adjustment')
  c.execute('UPDATE products SET qty=qty+? WHERE id=?',(delta,pid))
  c.execute('INSERT INTO movements(product_id,delta,action,username) VALUES(?,?,?,?)',(pid,delta,'RECEIPT' if delta>0 else 'ADJUSTMENT',user))
def sale(cart,user):
 if not cart:raise ValueError('Select at least one product')
 c=db()
 try:
  c.execute('BEGIN IMMEDIATE');items=[]
  for pid,n in cart.items():
   p=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
   if not p or n<=0 or n>p['qty']:raise ValueError(f'Insufficient stock or invalid quantity: {pid}')
   items.append((p,n))
  total=sum(p['price']*n for p,n in items)
  sid=c.execute('INSERT INTO sales(username,total) VALUES(?,?)',(user,total)).lastrowid
  for p,n in items:
   c.execute('UPDATE products SET qty=qty-? WHERE id=?',(n,p['id']))
   c.execute('INSERT INTO lines(sale_id,product_id,qty,price,cost) VALUES(?,?,?,?,?)',(sid,p['id'],n,p['price'],p['cost']))
   c.execute('INSERT INTO movements(product_id,delta,action,username) VALUES(?,?,?,?)',(p['id'],-n,'SALE',user))
  c.commit();return sid,total
 except Exception:c.rollback();raise
 finally:c.close()
def money(n):return f'${n/100:,.2f}'
init()
roles={'manager':'Manager','bookkeeper':'Bookkeeper','sales':'Sales Clerk','inventory':'Inventory Staff'}
if 'user' not in st.session_state:st.session_state.user=None
if not st.session_state.user:
 st.title('📦 Apex Retail & Distribution LLC')
 st.subheader('Inventory & Sales Management — Academic Prototype')
 st.info('Demo usernames: manager, bookkeeper, sales, inventory. Password: Demo123!')
 with st.form('login'):
  u=st.text_input('Username').strip().lower();p=st.text_input('Password',type='password')
  if st.form_submit_button('Sign in',type='primary'):
   if u in roles and hashlib.sha256(p.encode()).digest()==hashlib.sha256(b'Demo123!').digest():st.session_state.user=u;st.rerun()
   else:st.error('Invalid credentials')
 st.stop()
u=st.session_state.user;r=roles[u];finance=u in ('manager','bookkeeper');stock=u in ('manager','inventory');sell=u in ('manager','sales')
with st.sidebar:
 st.title('APEX RETAIL');st.caption('Academic proof of concept');st.write(f'**{u}** — {r}')
 page=st.radio('Navigation',['Dashboard','Products','Inventory','Sales','Reports','Audit Trail','Demo Guide'])
 if st.button('Sign out'):st.session_state.user=None;st.rerun()
 st.caption('Simulated data. Not production software.')
p=query('SELECT * FROM products ORDER BY name');names={x['id']:f"{x['sku']} — {x['name']} (stock {x['qty']})" for x in p}
def table(ps):
 return pd.DataFrame([dict(SKU=x['sku'],Product=x['name'],Stock=x['qty'],Reorder=x['reorder'],Price=money(x['price']),Status='LOW STOCK' if x['qty']<=x['reorder'] else 'OK',**({'Cost':money(x['cost'])} if finance else {})) for x in ps])
if page=='Dashboard':
 st.title('📊 Dashboard');ss=query('SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM sales')[0];low=[x for x in p if x['qty']<=x['reorder']]
 a,b,c,d=st.columns(4);a.metric('Products',len(p));b.metric('Units in Stock',sum(x['qty'] for x in p));c.metric('Low Stock',len(low));d.metric('Sales Revenue',money(ss['total']))
 st.dataframe(table(p),hide_index=True,use_container_width=True)
elif page=='Products':
 st.title('📦 Products');st.dataframe(table(p),hide_index=True,use_container_width=True)
 if stock:
  with st.form('product'):
   a,b=st.columns(2);sku=a.text_input('SKU');name=b.text_input('Name');cost=a.number_input('Unit cost ($)',0.0,step=0.5);price=b.number_input('Selling price ($)',0.0,step=0.5);reorder=st.number_input('Reorder threshold',0,step=1)
   if st.form_submit_button('Add Product'):
    try:
     if not sku.strip() or not name.strip():raise ValueError('SKU and name are required')
     with db() as c:c.execute('INSERT INTO products(sku,name,cost,price,reorder) VALUES(?,?,?,?,?)',(sku.upper().strip(),name.strip(),round(cost*100),round(price*100),reorder))
     st.success('Product saved');st.rerun()
    except (ValueError,sqlite3.IntegrityError) as e:st.error(str(e))
 else:st.info('Read-only product access')
elif page=='Inventory':
 st.title('📥 Receive / Adjust Inventory')
 if not stock:st.error('Access denied: inventory changes require Manager or Inventory Staff')
 else:
  with st.form('stock'):
   pid=st.selectbox('Product',list(names),format_func=lambda k:names[k]);delta=st.number_input('Quantity change (+ receive, − adjust)',value=10,step=1)
   if st.form_submit_button('Update Inventory'):
    try:receive(pid,delta,u);st.success('Stock updated and movement logged');st.rerun()
    except ValueError as e:st.error(str(e))
 st.dataframe(table(p),hide_index=True,use_container_width=True)
elif page=='Sales':
 st.title('🛒 Record a Sale')
 if not sell:st.error('Access denied: only Manager and Sales Clerk can sell')
 else:
  with st.form('sale'):
   cart={}
   for x in p:
    n=st.number_input(f"{x['sku']} — {x['name']} | {x['qty']} available | {money(x['price'])}",min_value=0,step=1,key=f"qty{x['id']}")
    if n:cart[x['id']]=n
   if st.form_submit_button('Complete Sale',type='primary'):
    try:
     sid,total=sale(cart,u);st.session_state.last_sale=f'Sale #{sid} completed: {money(total)}';st.rerun()
    except ValueError as e:st.error(f'Sale rejected: {e}')
  if st.session_state.get('last_sale'):st.success(st.session_state.last_sale)
 st.dataframe(pd.DataFrame(query('SELECT id,created,username,total FROM sales ORDER BY id DESC')),hide_index=True,use_container_width=True)
elif page=='Reports':
 st.title('📈 Reports');a,b,c=st.tabs(['Low Stock','Sales Summary','Gross Profit'])
 with a:st.dataframe(table([x for x in p if x['qty']<=x['reorder']]),hide_index=True,use_container_width=True)
 with b:
  s=query('SELECT id,created,username,total FROM sales ORDER BY id DESC');st.metric('Sales Revenue',money(sum(x['total'] for x in s)));st.dataframe(pd.DataFrame([dict(Sale=x['id'],Date=x['created'],User=x['username'],Revenue=money(x['total'])) for x in s]),hide_index=True,use_container_width=True)
 with c:
  if not finance:st.error('Access denied: margins are restricted to Manager and Bookkeeper')
  else:
   z=query('SELECT COALESCE(SUM(qty*price),0) rev,COALESCE(SUM(qty*cost),0) costs FROM lines')[0];a,b,c=st.columns(3);a.metric('Revenue',money(z['rev']));b.metric('Cost of Goods Sold',money(z['costs']));c.metric('Gross Profit',money(z['rev']-z['costs']))
elif page=='Audit Trail':
 st.title('🧾 Inventory Audit Trail')
 if u=='sales':st.error('Access denied')
 else:st.dataframe(pd.DataFrame(query('SELECT m.created,p.sku,m.delta,m.action,m.username FROM movements m JOIN products p ON p.id=m.product_id ORDER BY m.id DESC')),hide_index=True,use_container_width=True)
else:
 st.title('Live Demonstration Guide')
 st.markdown('''1. Sign in as **manager** (password **Demo123!**).\n2. Dashboard: Bounty Paper Towels starts at **20 units**; reorder threshold **10**.\n3. Sales: sell **12** Bounty units; stock falls to **8**.\n4. Reports > Low Stock: Bounty is flagged.\n5. Attempt to sell **10** more Bounty units; sale is rejected.\n6. Inventory: receive **15** Bounty units; stock rises to **23**.\n7. Reports: show sales and gross profit. Audit Trail: show stock movements.\n8. Sign out; log in as **sales** and demonstrate denied inventory and margin access.\n\n**Implemented:** login, role-limited navigation, product creation, receipts/adjustments, sales, stock validation, atomic database transactions, low-stock and sales reporting, margin reporting, inventory audit.\n\n**Not implemented:** returns, supplier purchasing, deployment-grade security, external integrations, automated backups, POS/barcode integration.\n\n**Academic prototype only:** all data simulated; no claims of production readiness or achieved business improvements.''')
 if u=='manager':
  with st.expander('Reset demonstration data'):
   st.warning('Deletes all saved demonstration transactions.')
   if st.button('Reset sample database'):
    DB.unlink(missing_ok=True);init();st.success('Reset complete');st.rerun()
