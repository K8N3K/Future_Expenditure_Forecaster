# Future Expenditure Forecaster — Progress

The first thing I put on the page was a purchase date field. Ten sessions later, I could upload a receipt, pick the date it belonged to, and see the subtotal show up in my spending history. I used ChatGPT for code examples and debugging along the way. This is my account of how the project came together.

## Session 1 — Getting one expense from the page to Python

My first goal was small. I wanted to enter a date, an amount, and a category, click Submit, and see what Python received. I split the project into a frontend, a FastAPI backend, and a place to store the data.

I got stuck on the HTML before I even reached the backend. Pressing Tab didn’t generate the skeleton, and my first draft had the heading and form inside `<head>`. Writing the page out helped me see where `<body>` belonged. After checking the health endpoint, I submitted an expense to `POST /expenses` and got a response.

## Session 2 — Making a purchase survive a refresh

The server could tell me “Expense saved,” but I wanted to see that purchase again after refreshing the page. I added SQLite storage, a route to read the saved rows, and a history table that refreshed after each save.

This was also where I settled on how to store money. A purchase of ₹149.50 goes into the database as `14950` paise. The frontend formats it as rupees for display. I left the forecast area as a placeholder while I got saving and reading expenses working.

## Session 3 — Adding a receipt form and asking where the data went

I added a JPEG picker and started working on weekly and monthly views, dark mode, and the page layout. For receipts, the part I wanted to keep was the amount. Once the reader had extracted it, I had no use for a stored copy of the photo. Connecting the actual model came later.

Then I asked a question I’d missed when building the form: if nobody logs in, whose history shows up on the page? The SQLite file lived on the server, and nothing tied a row to a particular visitor. I wanted people to be able to open the site and keep their own expenses without making an account. That led me to browser storage.

## Session 4 — Figuring out IndexedDB in the console

Before changing the expense form, I opened a practice database and inspected its `expenses` object store in the browser console. More than once I got `undefined` and thought something had failed. What finally helped was reading the records back. A console statement could finish without returning a value, and the database request could still succeed asynchronously.

Once I saw my expenses come back as an array, wiring IndexedDB into the dashboard made more sense. I also understood what I’d be asking users to rely on: refreshing the page keeps their purchases, while clearing the site’s data removes that browser’s copy.

## Session 5 — Connecting the spending forecast

I connected my weekly and monthly forecasting work to FastAPI. The model uses simple exponential smoothing on spending totals. I kept the current period out of training because a Wednesday total only tells me what I’ve spent by Wednesday. The dashboard can still show that amount while the model learns from completed weeks.

The first version read weekly and monthly CSVs. After moving the dashboard to IndexedDB, I could add a purchase in the browser while the CSV on the server stayed exactly the same. I started changing the request so the forecast would use the period totals behind the dashboard.

## Session 6 — Understanding the three-week message

One screen had me convinced the forecast was broken. It showed ₹235 spent that week, three bars on the chart, and a message asking for three completed weeks. Looking closely at the dates cleared it up. The bars were for 30 November, 7 December, and 14 December. I was looking at the week beginning 14 December, so only the first two counted as completed history.

I traced the request from the browser to `POST /forecast`. The browser sends a start date and total in paise for each recorded period. The backend checks the boundaries against the Asia/Kolkata calendar, orders the completed periods, and returns their count with the prediction. Showing that count made the waiting message easier to understand. I also handled failed requests and late responses so switching periods wouldn’t leave the previous forecast on screen.

## Session 7 — Making the charts visible

I wanted to explore one week or month without filling the whole page with graphs. I put **Purchases** and **Charts** in the same history section. One view lists the entries. The other shows daily spending and the share for each category.

My first chart showed the weekday names and “Groceries · ₹89.00 · 100.0%.” The graph itself was missing. That ₹89 label was the clue: the app had already found the purchase and calculated its share. I fixed the styles for the bars and category graphic, then used the same purchase to check that Groceries filled the whole chart.

## Session 8 — Editing and deleting an expense

I built editing first. Clicking **Edit** brings the purchase back into the form with its original ID. Keeping that ID mattered because saving a correction as a new row would make both amounts count toward the forecast.

Deletion came next, in its own commit. I added a confirmation before removing the record from IndexedDB. After either kind of change, the history, totals, and charts refresh together. That way I can correct an amount once and see the correction wherever that purchase is counted.

## Session 9 — Saving what the receipt model read

My Donut model could already read a sample receipt in Colab. To use it from the website, I passed the decoded JPEG from FastAPI to the model and cached the local checkpoint after its first load. The output needed a little work. The subtotal could sit inside a dictionary or a list, and a value like `17,000` needed parsing. I used `sub_total.subtotal_price` and accepted a result when it gave me one clear amount.

The first successful read exposed the next problem: I could see the price, but the purchase never appeared in history. I added a date field beside the photo picker and saved the subtotal to IndexedDB under **Other**. I could then edit the entry like a manual purchase. Two smaller fixes from this session were correcting the indentation that stopped Uvicorn from starting and cleaning up trailing whitespace that Git caught before a commit.

## Session 10 — Cleaning up the dashboard

The “Last 6 weeks” and “Last 6 months” block took up a lot of space for information I could already find in history. I replaced it with a category breakdown for the current period. I use **Bars** to compare amounts and **Pie** to see how much of the total belongs to each category. Switching between them keeps the same underlying purchases.

I also took out the green background, aligned the cards, and used neutral surfaces with an indigo accent in both themes. Some of the old inline styles were overriding the stylesheet, so I brought the dashboard styling together in CSS. I kept the Week/Month dropdown, committed the redesign, and added a README explaining how to run the app, where the data lives, and which weights the receipt reader needs.

That’s where I wrapped up Session 10. The app runs locally. I’m keeping deployment as a separate phase, including the work to make the receipt checkpoint available on the host.
