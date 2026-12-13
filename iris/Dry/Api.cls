Class Dry.Api Extends %CSP.REST
{
Parameter CONTENTTYPE = "application/json";
XData UrlMap
{
<Routes>
  <Route Url="/weather" Method="POST" Call="Ingest"/>
  <Route Url="/weather" Method="GET" Call="Weather"/>
  <Route Url="/lots/:sku" Method="GET" Call="Lot"/>
  <Route Url="/plan" Method="GET" Call="Plan"/>
</Routes>
}

ClassMethod Ingest() As %Status
{
    Set sc=##class(Ens.Director).CreateBusinessService("DryShift Weather",.service)
    Quit:$$$ISERR(sc) sc
    Set msg=##class(Ens.StringContainer).%New()
    Set msg.StringValue=%request.Content.Read(12000)
    Set sc=service.ProcessInput(msg,.out)
    If $$$ISOK(sc) Write out.StringValue
    Quit sc
}

ClassMethod Weather() As %Status
{
    Write $get(^DryShift("weather"),"{}")
    Quit $$$OK
}

ClassMethod Lot(sku As %String) As %Status
{
    Set day=$get(%request.Data("day",1),"2026-12-14")
    Write ..Run(sku,day,0,0,0)
    Quit $$$OK
}

ClassMethod Plan() As %Status
{
    Set slots=+$get(%request.Data("slots",1),20),minutes=+$get(%request.Data("minutes",1),60)
    Set feed=##class(Dry.Briefing).Forecast(),peak=+feed.peak
    Set result={}.%FromJSON(..Run("","2026-12-14",slots,minutes,peak))
    Set result.weather=feed,result.suppliers=..Suppliers()
    Do result.%ToJSON()
    Quit $$$OK
}

ClassMethod Suppliers() As %DynamicArray
{
    Set vendors=[]
    Set list=##class(%SQL.Statement).%ExecDirect(,"SELECT uid, name FROM SC_Data.Supplier")
    While list.%Next() {
        Set names(list.%GetData(1))=list.%GetData(2)
    }
    Set query=##class(Dry.Briefing).Rows(##class(Dry.Briefing).#SupplierMDX)
    For row=1:1:query.%GetRowCount() {
        Do query.%GetOrdinalLabel(.label,2,row)
        Set uid=label(1),name=$get(names(uid),uid)
        Set rate=+$fnumber(query.%GetOrdinalValue(1,row),"",1)
        Do vendors.%Push({"code":(uid),"name":(name),"rate":(rate),"due":(+query.%GetOrdinalValue(3,row)),"met":(+query.%GetOrdinalValue(2,row))})
    }
    Quit vendors
}

ClassMethod Run(sku As %String, day As %String, slots As %Integer, minutes As %Integer, peak As %Integer) As %String [ Language = python ]
{
    import json, dryshift_planner
    return json.dumps(dryshift_planner.run(sku, day, slots, minutes, peak))
}
}
