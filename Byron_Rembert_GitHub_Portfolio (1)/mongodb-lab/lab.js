// Week 11 MongoDB Assignment - Byron Rembert
// Run on a fresh mongodb_lab database. Refuses to overwrite existing lab collections.
db = db.getSiblingDB("mongodb_lab");
function show(n, value) { print("\nExercise " + n); printjson(value); }
// Exercise 1: Setup
const seed = {
  "products": [
    {
      "_id": 201,
      "sku": "LAP-13",
      "name": "Laptop Air 13",
      "category": "Computers",
      "price": 999.99,
      "active": true,
      "attributes": {
        "ram_gb": 16,
        "storage_gb": 512,
        "color": "silver"
      },
      "tags": [
        "laptop",
        "portable",
        "student"
      ]
    },
    {
      "_id": 202,
      "sku": "MOUSE-WL",
      "name": "Wireless Mouse",
      "category": "Accessories",
      "price": 39.99,
      "active": true,
      "attributes": {
        "connection": "wireless",
        "buttons": 5,
        "color": "black"
      },
      "tags": [
        "mouse",
        "wireless"
      ]
    },
    {
      "_id": 203,
      "sku": "ROUTER-6",
      "name": "WiFi 6 Router",
      "category": "Networking",
      "price": 179.99,
      "active": true,
      "attributes": {
        "wifi_standard": "802.11ax",
        "ports": 4
      },
      "tags": [
        "networking",
        "wifi"
      ]
    },
    {
      "_id": 204,
      "sku": "DESK-STAND",
      "name": "Standing Desk",
      "category": "Office",
      "price": 549.99,
      "active": true,
      "attributes": {
        "width_in": 60,
        "motorized": true,
        "finish": "walnut"
      },
      "tags": [
        "office",
        "desk"
      ]
    },
    {
      "_id": 205,
      "sku": "HEAD-STUDIO",
      "name": "Studio Headphones",
      "category": "Audio",
      "price": 149.99,
      "active": false,
      "attributes": {
        "connection": "wired",
        "impedance_ohms": 80
      },
      "tags": [
        "audio",
        "headphones",
        "studio"
      ]
    }
  ],
  "customers": [
    {
      "_id": 101,
      "name": "Emma Carter",
      "email": "emma@example.test",
      "state": "SC",
      "loyalty_points": 140
    },
    {
      "_id": 102,
      "name": "Liam Brooks",
      "email": "liam@example.test",
      "state": "NC",
      "loyalty_points": 80
    },
    {
      "_id": 103,
      "name": "Olivia Turner",
      "email": "olivia@example.test",
      "state": "SC",
      "loyalty_points": 220
    }
  ],
  "orders": [
    {
      "_id": 1001,
      "order_date": "2026-10-01T14:00:00Z",
      "status": "Completed",
      "customer": {
        "customer_id": 101,
        "name": "Emma Carter",
        "email": "emma@example.test"
      },
      "items": [
        {
          "product_id": 201,
          "sku": "LAP-13",
          "name": "Laptop Air 13",
          "quantity": 1,
          "unit_price": 999.99
        },
        {
          "product_id": 202,
          "sku": "MOUSE-WL",
          "name": "Wireless Mouse",
          "quantity": 2,
          "unit_price": 39.99
        }
      ]
    },
    {
      "_id": 1002,
      "order_date": "2026-10-03T18:15:00Z",
      "status": "Processing",
      "customer": {
        "customer_id": 102,
        "name": "Liam Brooks",
        "email": "liam@example.test"
      },
      "items": [
        {
          "product_id": 203,
          "sku": "ROUTER-6",
          "name": "WiFi 6 Router",
          "quantity": 1,
          "unit_price": 179.99
        }
      ]
    },
    {
      "_id": 1003,
      "order_date": "2026-10-07T13:30:00Z",
      "status": "Completed",
      "customer": {
        "customer_id": 101,
        "name": "Emma Carter",
        "email": "emma@example.test"
      },
      "items": [
        {
          "product_id": 202,
          "sku": "MOUSE-WL",
          "name": "Wireless Mouse",
          "quantity": 1,
          "unit_price": 39.99
        },
        {
          "product_id": 204,
          "sku": "DESK-STAND",
          "name": "Standing Desk",
          "quantity": 1,
          "unit_price": 549.99
        }
      ]
    },
    {
      "_id": 1004,
      "order_date": "2026-10-09T16:20:00Z",
      "status": "Cancelled",
      "customer": {
        "customer_id": 103,
        "name": "Olivia Turner",
        "email": "olivia@example.test"
      },
      "items": [
        {
          "product_id": 205,
          "sku": "HEAD-STUDIO",
          "name": "Studio Headphones",
          "quantity": 1,
          "unit_price": 149.99
        }
      ]
    }
  ],
  "reviews": [
    {
      "_id": 1,
      "product_id": 201,
      "customer_id": 101,
      "rating": 5,
      "title": "Great laptop",
      "body": "Fast and lightweight."
    },
    {
      "_id": 2,
      "product_id": 202,
      "customer_id": 103,
      "rating": 4,
      "title": "Solid mouse",
      "body": "Good battery life."
    },
    {
      "_id": 3,
      "product_id": 201,
      "customer_id": 102,
      "rating": 4,
      "title": "Very good",
      "body": "Works well for school."
    },
    {
      "_id": 4,
      "product_id": 204,
      "customer_id": 101,
      "rating": 5,
      "title": "Excellent desk",
      "body": "Motor is quiet."
    }
  ]
};
const names = [...Object.keys(seed), "validated_products"];
if (db.getCollectionNames().some(n => names.includes(n))) throw new Error("Use a fresh mongodb_lab database; existing collections were not changed.");
for (const [name, docs] of Object.entries(seed)) {
  if (name === "orders") docs.forEach(o => o.order_date = new Date(o.order_date));
  db.createCollection(name); db.getCollection(name).insertMany(docs);
}
show(1, Object.keys(seed).map(n => ({collection:n,count:db.getCollection(n).countDocuments({})})));
// Exercise 2: Inspect documents
show(2, Object.keys(seed).map(n => ({collection:n,document:db.getCollection(n).findOne()})));
// Exercise 3: See written explanation: embed bounded order items; reference reviews.
// Exercise 4
show(4, db.products.find({active:true}).toArray());
// Exercise 5
show(5, db.products.find({price:{$gt:100}}, {_id:0,name:1,sku:1,price:1,category:1}).toArray());
// Exercise 6
show(6, db.products.find({category:{$in:["Computers","Networking"]}}).toArray());
// Exercise 7
show(7, db.products.find({tags:"wireless"}).toArray());
// Exercise 8
show(8, db.products.find({"attributes.color":{$in:["silver","black"]}}).toArray());
// Exercise 9
show(9, db.products.find({"attributes.ports":{$exists:true}}).toArray());
// Exercise 10
show(10, db.orders.find({"customer.customer_id":101}).toArray());
// Exercise 11
show(11, db.orders.find({"items.product_id":202}).toArray());
// Exercise 12
show(12, db.orders.find({"items.quantity":{$gte:2}}).toArray());
// Exercise 13
show(13, db.orders.find({status:"Completed"},{_id:1,"customer.name":1,status:1,items:1}).toArray());
// Exercise 14: Both conditions must match the same item.
show(14, db.orders.find({items:{$elemMatch:{product_id:202,quantity:{$gte:2}}}}).toArray());
// Exercise 15
show(15, db.products.insertOne({_id:206,sku:"KEY-MECH",name:"Mechanical Keyboard",category:"Accessories",price:89.99,active:true,attributes:{connection:"wired",switch_type:"brown"},tags:["keyboard","mechanical"]}));
show(15, db.products.findOne({_id:206}));
// Exercise 16
show(16, db.products.updateOne({_id:202},{$inc:{price:5}})); show(16,db.products.findOne({_id:202}));
// Exercise 17
show(17, db.products.updateOne({_id:201},{$addToSet:{tags:"featured"}}));
show(17, db.products.updateOne({_id:201},{$addToSet:{tags:"featured"}})); show(17,db.products.findOne({_id:201}));
// Exercise 18
show(18, db.products.updateOne({_id:204},{$set:{"attributes.finish":"black"}})); show(18,db.products.findOne({_id:204}));
// Exercise 19
show(19, db.products.deleteOne({_id:206})); show(19,db.products.find({},{_id:1}).sort({_id:1}).toArray()); show(19,db.products.countDocuments({}));
// Exercise 20
const total = {$sum:{$map:{input:"$items",as:"i",in:{$multiply:["$$i.quantity","$$i.unit_price"]}}}};
show(20,db.orders.aggregate([{$project:{_id:1,customer_name:"$customer.name",status:1,order_total:{$round:[total,2]}}},{$sort:{_id:1}}]).toArray());
// Exercise 21
show(21,db.orders.aggregate([{$match:{status:"Completed"}},{$group:{_id:null,revenue:{$sum:total}}},{$project:{_id:0,revenue:{$round:["$revenue",2]}}}]).toArray());
// Exercise 22
show(22,db.orders.aggregate([{$match:{status:"Completed"}},{$group:{_id:"$customer.customer_id",customer_name:{$first:"$customer.name"},completed_orders:{$sum:1},total_spending:{$sum:total}}},{$project:{_id:0,customer_id:"$_id",customer_name:1,completed_orders:1,total_spending:{$round:["$total_spending",2]}}},{$sort:{total_spending:-1,customer_id:1}}]).toArray());
// Exercise 23
show(23,db.orders.aggregate([{$match:{status:{$ne:"Cancelled"}}},{$unwind:"$items"},{$group:{_id:"$items.product_id",product_name:{$first:"$items.name"},units_sold:{$sum:"$items.quantity"}}},{$sort:{units_sold:-1,_id:1}}]).toArray());
// Exercise 24
const reviewGroup = {$group:{_id:"$product_id",review_count:{$sum:1},average_rating:{$avg:"$rating"}}};
show(24,db.reviews.aggregate([reviewGroup,{$sort:{_id:1}}]).toArray());
// Exercise 25
show(25,db.reviews.aggregate([reviewGroup,{$lookup:{from:"products",localField:"_id",foreignField:"_id",as:"product"}},{$unwind:"$product"},{$project:{_id:0,product_id:"$_id",product_name:"$product.name",current_price:"$product.price",review_count:1,average_rating:1}},{$sort:{product_id:1}}]).toArray());
// Exercise 26: See written stage explanations.
// Exercise 27: Filter cancelled orders before expanding arrays.
// Exercise 28
show(28,db.products.createIndex({sku:1},{unique:true,name:"unique_sku"}));
try { db.products.insertOne({_id:207,sku:"LAP-13",name:"Duplicate test",category:"Computers",price:1,active:true}); print("UNEXPECTED: duplicate accepted"); } catch(e) { show(28,{code:e.code,message:e.message}); }
// Capture baseline plans before creating the supporting indexes (Exercise 31).
const orderQuery = {"customer.customer_id":101};
const productQuery = {category:"Computers",price:{$gt:100}};
const beforeOrder = db.orders.find(orderQuery).sort({order_date:-1}).explain("executionStats");
const beforeProduct = db.products.find(productQuery).explain("executionStats");
// Exercise 29
show(29,db.orders.createIndex({"customer.customer_id":1,order_date:-1},{name:"customer_date"}));
// Exercise 30
show(30,db.products.createIndex({category:1,price:1},{name:"category_price"}));
// Exercise 31: Compare baseline, optimizer choice and explicitly hinted index.
function plan(label,e) { show(31,{label,winningPlan:e.queryPlanner.winningPlan,nReturned:e.executionStats.nReturned,totalDocsExamined:e.executionStats.totalDocsExamined,totalKeysExamined:e.executionStats.totalKeysExamined}); }
plan("Orders before",beforeOrder); plan("Products before",beforeProduct);
plan("Orders after (optimizer)",db.orders.find(orderQuery).sort({order_date:-1}).explain("executionStats"));
plan("Products after (optimizer)",db.products.find(productQuery).explain("executionStats"));
plan("Orders after (hinted)",db.orders.find(orderQuery).sort({order_date:-1}).hint("customer_date").explain("executionStats"));
plan("Products after (hinted)",db.products.find(productQuery).hint("category_price").explain("executionStats"));
// Exercise 32
show(32,db.createCollection("validated_products",{validator:{$jsonSchema:{bsonType:"object",required:["sku","name","price","active"],properties:{sku:{bsonType:"string"},name:{bsonType:"string"},price:{bsonType:["double","int","long","decimal"],minimum:0},active:{bsonType:"bool"}}}},validationLevel:"strict",validationAction:"error"}));
// Exercise 33
show(33,db.validated_products.insertOne({_id:1,sku:"VALID-1",name:"Valid product",price:199.99,active:true}));
// Exercise 34
try { db.validated_products.insertOne({_id:2,sku:"INVALID-1",name:"Invalid product",price:"199.99",active:true}); print("UNEXPECTED: invalid document accepted"); } catch(e) { show(34,{code:e.code,message:e.message,details:e.errInfo}); }
show(34,db.validated_products.find().toArray());
// Exercise 35: Preserve historical customer email snapshot.
// Exercise 36: Preserve historical product name snapshot.
// Exercise 37: Reference unbounded reviews.
// Exercise 38: See written design decisions.
// Exercise 39: Support system collections (separate database).
const support = db.getSiblingDB("mongodb_support_design");
for (const n of ["customers","orders","users","tickets","comments"]) if (!support.getCollectionNames().includes(n)) support.createCollection(n);
// tickets: {_id,customer_id,order_id,status,status_history:[{status,changed_at,author_id}],tags:[],metadata:{},created_at}
// comments: {_id,ticket_id,author_id,body,created_at}
// customers, orders and users hold referenced records.
// Exercise 40: Example query parameters; no support-ticket sample data supplied.
show(40,support.tickets.find({customer_id:101,status:"Open"}).toArray());
show(40,support.tickets.find({tags:"billing"}).toArray());
show(40,support.comments.find({ticket_id:1}).sort({created_at:-1}).limit(20).toArray());
show(40,support.tickets.aggregate([{$group:{_id:"$status",ticket_count:{$sum:1}}},{$sort:{ticket_count:-1}}]).toArray());
// Exercise 41
show(41,support.tickets.createIndex({customer_id:1,status:1}));
show(41,support.tickets.createIndex({tags:1}));
show(41,support.comments.createIndex({ticket_id:1,created_at:-1}));
