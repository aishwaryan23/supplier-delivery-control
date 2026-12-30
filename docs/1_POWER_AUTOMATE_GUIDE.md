# Build the Power Automate flows

You build three flows. Plan about half a day. All actions are standard connectors, so a normal
Microsoft 365 school licence should be enough.

All three flows were built and saved in a university account in December 2026. What was tested there is listed in the README.
Button names can differ a little, because Microsoft changes the designer often. If a step does not work,
send the error text and it can be fixed.

## 0. Check your account first (5 minutes)

Sign in with your university account at each address:

| Open | You need to see |
|---|---|
| https://make.powerautomate.com | the button **Create** |
| https://www.microsoft365.com/launch/sharepoint | the button **Create site** (or a site that you own) |

No **Create site** button? Open Microsoft Teams and create a new private team called `Supplier Deliveries`. Teams creates a
SharePoint site for it. In the team's channel, open **Files > Open in SharePoint**. If that is blocked too, stop here and ask.

## 1. Create the folder and the lists

Everything lives on one SharePoint site.

1. **Site:** in SharePoint, choose **Create site**, team site, name `Supplier Deliveries`. Keep it private.
2. **Folder:** on the site, open **Documents** and create a folder `DeliveryIncoming`. The supplier files go there.
3. **Lists:** on the site's home page, choose **New > List** and create the four blank lists below. Type the column names
   exactly like this, without spaces. Every list already has a column `Title`. It holds the order line number.

| List | Columns to add |
|---|---|
| `Deliveries` | `PONumber` text, `ItemName` text, `Country` text, `OrderedQty` number, `DeliveredQty` number, `PlannedDate` date, `DeliveredDate` date, `DaysLate` number, `SourceFile` text |
| `Errors` | `Reason` text, `SourceFile` text |
| `Cases` | `PONumber` text, `CaseType` text, `Priority` text, `DaysLate` number, `MissingQty` number, `Status` text, `ManagerComment` text |
| `Messages` | `MessageText` multiple lines of text, with **enhanced rich text** turned on under *More options* |

**Why a list for messages?** The flows need to tell you something: a report, a reminder, a failure. The simple *Mail* connector
answers "currently restricted for new tenants" in this university account, and Outlook was not wanted. So the flows write
each message into the list `Messages`. In a company you would use Outlook or Teams for this step.

**Quick way to enter expressions:** type them in a normal field as `@{...}`, for example `@{outputs('OnTimeRate')}`. The designer
accepts this as a real expression. Fields that need a whole list (*From* in *Filter array* and *Create HTML table*) use `@...` without the
brackets. Open **Code view** of the step to check it.

## 2. Flow 1: Delivery check

**Create > Automated cloud flow.** Name: `Delivery check`.

1. **Trigger:** SharePoint, *When a file is created (properties only)*.
   - Site Address: `Supplier Deliveries`. If it is not in the list, choose *Enter custom value* and paste the address of the site.
   - Library Name: `Documents`.
   - Folder: click the folder icon and choose `DeliveryIncoming`. If you leave it empty, every file in the library starts the flow.
2. **Excel Online (Business), *List rows present in a table*.**
   - Location: the same site, `Supplier Deliveries`. Document Library: `Documents`.
   - File: choose *Enter custom value*. Then click the lightning icon and insert **Identifier** from the trigger.
     Do not use **ID**: that is only a number, and Excel cannot find the file with it.
   - Table: enter the custom value `Deliveries`.
   - Advanced: **DateTime Format = ISO 8601**.
   - Settings: turn on **Pagination**, threshold 5000. Without it you get only 256 rows.
3. **Apply to each** over **value** from step 2. In its settings, set concurrency to 1, so that two
   rows cannot pass the duplicate check at the same moment.

   Rename the loop to `Apply to each`. The new designer may call it `For each`, and the expressions need this name.

Put these steps inside the loop. Rename each action exactly as shown, because the expressions use the names.
Enter the code in the **fx** (expression) field.

**Important:** in the *Create item* steps, always enter the expressions shown here. Do not pick fields from the list of dynamic
content. Otherwise the designer can put an extra `For each` around the step. The run then stays green, but nothing is saved. If an extra
loop appears, drag the step out of it, delete the empty loop, and enter the expressions again.

**3a. Compose**, name `CheckFields`

```
if(or(empty(trim(string(coalesce(items('Apply_to_each')?['OrderLineID'],'')))),empty(trim(string(coalesce(items('Apply_to_each')?['PONumber'],'')))),empty(trim(string(coalesce(items('Apply_to_each')?['OrderedQty'],'')))),empty(trim(string(coalesce(items('Apply_to_each')?['DeliveredQty'],'')))),empty(trim(string(coalesce(items('Apply_to_each')?['PlannedDate'],'')))),empty(trim(string(coalesce(items('Apply_to_each')?['DeliveredDate'],''))))),'MISSING_VALUE',if(and(isInt(string(items('Apply_to_each')?['OrderedQty'])),isInt(string(items('Apply_to_each')?['DeliveredQty']))),'OK','WRONG_QUANTITY'))
```

**3b. Condition**, name `Fields are usable`: `outputs('CheckFields')` *is equal to* `OK`

**False branch:** SharePoint *Create item* in `Errors`.
Title = `coalesce(items('Apply_to_each')?['OrderLineID'],'(empty)')`, Reason = `outputs('CheckFields')`, SourceFile = `triggerOutputs()?['body/{FilenameWithExtension}']`.

**True branch:**

1. **Compose**, name `CheckQuantity`

   ```
   if(or(lessOrEquals(int(items('Apply_to_each')?['OrderedQty']),0),less(int(items('Apply_to_each')?['DeliveredQty']),0),greater(int(items('Apply_to_each')?['DeliveredQty']),int(items('Apply_to_each')?['OrderedQty']))),'WRONG_QUANTITY','OK')
   ```

2. **SharePoint *Get items***, name `FindDuplicate`. List `Deliveries`, Top Count 1, Filter Query (type it
   as text and insert the part in `@{ }` as an expression):

   ```
   Title eq '@{items('Apply_to_each')?['OrderLineID']}'
   ```

3. **Compose**, name `Reason`

   ```
   if(equals(outputs('CheckQuantity'),'WRONG_QUANTITY'),'WRONG_QUANTITY',if(greater(length(outputs('FindDuplicate')?['body/value']),0),'DUPLICATE','OK'))
   ```

4. **Condition**, name `Row is good`: `outputs('Reason')` *is equal to* `OK`
   - **False:** *Create item* in `Errors` as above, with Reason = `outputs('Reason')`.
   - **True:** the three steps below.

   a. **Compose**, name `DaysLate`

   ```
   max(0,div(sub(ticks(items('Apply_to_each')?['DeliveredDate']),ticks(items('Apply_to_each')?['PlannedDate'])),864000000000))
   ```

   (Ticks are very small time units. 864000000000 of them are one day.)

   b. **SharePoint *Create item*** in `Deliveries`:

   ```
   Title:         items('Apply_to_each')?['OrderLineID']
   PONumber:      items('Apply_to_each')?['PONumber']
   ItemName:      items('Apply_to_each')?['ItemName']
   Country:       items('Apply_to_each')?['Country']
   OrderedQty:    int(items('Apply_to_each')?['OrderedQty'])
   DeliveredQty:  int(items('Apply_to_each')?['DeliveredQty'])
   PlannedDate:   items('Apply_to_each')?['PlannedDate']
   DeliveredDate: items('Apply_to_each')?['DeliveredDate']
   DaysLate:      outputs('DaysLate')
   SourceFile:    triggerOutputs()?['body/{FilenameWithExtension}']
   ```

   c. **Condition**, name `Needs a case`, with **Or**:
   `outputs('DaysLate')` *is greater than* `0`, or
   `less(int(items('Apply_to_each')?['DeliveredQty']),int(items('Apply_to_each')?['OrderedQty']))` *is equal to* `true` (enter `true` as an expression).

   In its **True** branch: *Create item* in `Cases` with Status = `Open` as normal text, and

   ```
   Title:      items('Apply_to_each')?['OrderLineID']
   PONumber:   items('Apply_to_each')?['PONumber']
   DaysLate:   outputs('DaysLate')
   CaseType:   if(and(greater(outputs('DaysLate'),0),less(int(items('Apply_to_each')?['DeliveredQty']),int(items('Apply_to_each')?['OrderedQty']))),'Late and short',if(greater(outputs('DaysLate'),0),'Late','Short'))
   Priority:   if(greater(outputs('DaysLate'),14),'High','Normal')
   MissingQty: sub(int(items('Apply_to_each')?['OrderedQty']),int(items('Apply_to_each')?['DeliveredQty']))
   ```

4. **After the loop:** SharePoint *Create item* in `Messages`, name `SaveFailure`. Title:
   `Delivery check failed: @{triggerOutputs()?['body/{FilenameWithExtension}']}`. In its settings, under **Run after**, choose
   *has failed*, *is skipped* and *has timed out*, and not *is successful*. *Is skipped* matters: if the Excel step fails, the loop is skipped.

### Test flow 1

Save. Upload the files from `flow-demo/` to `DeliveryIncoming` in SharePoint **one at a time and in this order**. Wait until each run
is finished. Then open the lists and count the new rows, because
a green run alone does not prove that anything was saved. These are the correct results (the Python tests check the same numbers):

| File | New deliveries | New errors | New cases |
|---|---|---|---|
| `1_all_good.xlsx` | 6 | 0 | 0 |
| `2_with_errors.xlsx` | 1 | 5: two MISSING_VALUE, two WRONG_QUANTITY, one DUPLICATE | 0 |
| `3_late_and_short.xlsx` | 4 | 0 | 3: Late (1 day), Short, Late and short (48 days, High) |

The flow can need a few minutes to notice a new file. To test again, empty the three lists and upload the files under
new names, because replacing a file does not count as creating one.

## 3. Flow 2: Case approval

Separate from flow 1, so that every case waits on its own and the file check never has to wait for a manager.

1. **Trigger:** SharePoint *When an item is created*, list `Cases`.
2. **Initialize variable:** name `Answered`, type Boolean, value `false`.
3. **Approvals *Create an approval*.** Type *Approve/Reject - First to respond*. Title: `Case for order` + PONumber.
   Assigned to: your own address (you play the manager). Details: CaseType, Priority, DaysLate and MissingQty, and the sentence
   "Approve = we accept this delivery. Reject = escalate to the supplier."
4. After step 3, add **two parallel branches**.

**Left branch**
1. *Wait for an approval*, Approval ID from step 3.
2. *Set variable* `Answered` = `true`.
3. SharePoint *Update item* in `Cases`:

   ```
   Id:             triggerOutputs()?['body/ID']
   Title:          triggerOutputs()?['body/Title']
   Status:         if(equals(outputs('Wait_for_an_approval')?['body/outcome'],'Approve'),'Accepted','Escalated')
   ManagerComment: first(outputs('Wait_for_an_approval')?['body/responses'])?['comments']
   ```

   Leave the other fields empty. They keep their old values.

**Right branch**
1. *Delay*: 2 days. **Use 2 minutes for the test.**
2. *Condition*: `if(variables('Answered'),'yes','no')` is equal to `no`.
3. True: SharePoint *Create item* in `Messages`, name `SaveReminder`. Title: "Reminder: case for order ... is still open".

**Test:** create a case by hand in the list `Cases`. Answer one case at once: no reminder should come. Let the next one wait
for more than 2 minutes: a reminder should come. Then set the delay back to 2 days. The very first approval
can take a few minutes, because Microsoft creates a database in the background.

## 4. Flow 3: Monday report

**Create > Scheduled cloud flow.** Every week on Monday, 08:00, time zone Berlin.

1. SharePoint *Get items*, name `NewDeliveries`, list `Deliveries`, Top Count 5000, Filter Query:
   `Created ge '@{addDays(utcNow(),-7)}'`
2. The same for the list `Errors`, name `NewErrors`.
3. *Get items*, name `OpenCases`, list `Cases`, Filter Query: `Status eq 'Open'`
4. *Filter array*, name `LateOnes`, From = **value** of `NewDeliveries`. Choose *Edit in advanced mode*: `@greater(coalesce(item()?['DaysLate'],0),0)`
5. *Compose*, name `OnTimeRate`. The inner `max` avoids a division by zero in a week without deliveries.

   ```
   if(equals(length(outputs('NewDeliveries')?['body/value']),0),'no deliveries',concat(formatNumber(div(mul(100.0,sub(length(outputs('NewDeliveries')?['body/value']),length(body('LateOnes')))),max(1,length(outputs('NewDeliveries')?['body/value']))),'0.0'),' %'))
   ```

6. *Create HTML table*, name `CaseTable`, from **value** of `OpenCases`, custom columns: Order = `item()?['PONumber']`,
   Type = `item()?['CaseType']`, Priority = `item()?['Priority']`, Days late = `item()?['DaysLate']`.
7. SharePoint *Create item* in `Messages`, name `SaveReport`. Title: `Monday report` and the date. Text: the number of deliveries, the on-time rate,
   the number of errors, the number of open cases, and `body('CaseTable')` (the name of the table step).

**Test** with the *Run* button. After the three demo files it should say **81.8 %** on time (9 of 11 deliveries).

## 5. Optional: collect files from email

A fourth flow, not built. It needs an Outlook connection. Trigger: Outlook *When a new email arrives (V3)*, Subject Filter `Delivery report`, Only with
Attachments = Yes, Include Attachments = Yes. Loop over **Attachments** and rename the loop to `Apply to each`. If
`endsWith(toLower(items('Apply_to_each')?['name']),'.xlsx')` is `true`, use SharePoint *Create file* (site `Supplier Deliveries`,
folder `/Shared Documents/DeliveryIncoming`; choose it with the folder icon) with the attachment's
name and content. Flow 1 then starts by itself. Send yourself a demo file to test it.

## If a step fails

- **The run is green, but the list is empty:** look for an extra `For each` around the *Create item* step. Drag the step out of the
  loop and use the expressions from this guide.
- **Excel step, "not found":** File must be **Identifier**, and Location and Document Library must be the same as in the trigger.
- **Excel step, no table found:** Table must be the text `Deliveries`. That is the name of the table inside each Excel file.
- **An expression is not accepted:** paste it in the **fx** field, not in the normal text field, and check the action names.

## When you finish

Take screenshots of each flow, of one approval and of the Monday report for your GitHub page. Hide your email address.
