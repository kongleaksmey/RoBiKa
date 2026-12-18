function onEditHandler(e) {
    const sheet = e.source.getActiveSheet();
    const range = e.range;

    const row = range.getRow();
    const column = range.getColumn();

    if (row <= 1) return; // Skip header row

    // Get Report UUID from Column A (assumed hidden or first column)
    const uuidRange = sheet.getRange(row, 1);
    const reportUuid = uuidRange.getValue();

    if (!reportUuid) return;

    const fieldName = sheet.getRange(1, column).getValue();
    const newValue = e.value ?? "";
    const oldValue = e.oldValue ?? "";

    const payload = {
        report_uuid: reportUuid,
        field_name: fieldName,
        new_value: newValue,
        old_value: oldValue,
        edited_by: Session.getActiveUser().getEmail() || "Admin",
        edited_at: new Date().toISOString()
    };

    UrlFetchApp.fetch(
        "https://your-domain.com/api/v1/sheets/changes",
        {
            method: "post",
            contentType: "application/json",
            headers: {
                "X-Webhook-Secret": "YOUR_SECRET"
            },
            payload: JSON.stringify(payload)
        }
    );
}
