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
    Set feed={}.%FromJSON(^DryShift("weather")),peak=+feed.peak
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
        Set uid=list.%GetData(1),name=list.%GetData(2)
        Set query=##class(%DeepSee.ResultSet).%New()
        Set mdx="SELECT {[Measures].[OnTime],[Measures].[DueCount],[Measures].[MetCount]} ON 0 FROM [DryDeliveries] %FILTER [Vendor].[H1].[Code].&["_uid_"]"
        $$$ThrowOnError(query.%PrepareMDX(mdx))
        $$$ThrowOnError(query.%Execute())
        Set rate=+$fnumber(query.%GetOrdinalValue(1),"",1)
        Do vendors.%Push({"code":(uid),"name":(name),"rate":(rate),"due":(+query.%GetOrdinalValue(2)),"met":(+query.%GetOrdinalValue(3))})
    }
    Quit vendors
}

ClassMethod Run(sku As %String, day As %String, slots As %Integer, minutes As %Integer, peak As %Integer) As %String [ Language = python ]
{
    import json, runpy
    planner = runpy.run_path("/dryshift/iris/planner.py")
    return json.dumps(planner["run"](sku, day, slots, minutes, peak))
}
}
