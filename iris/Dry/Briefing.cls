/// Create the IRIS BI views behind the humidity and supplier sections of the shift report.
Class Dry.Briefing Extends %RegisteredObject
{
ClassMethod AddPivot(dashboard As %DeepSee.Dashboard.Definition, name As %String, cube As %String, mdx As %String, row As %Integer)
{
    Set query=##class(%DeepSee.ResultSet).%New()
    $$$ThrowOnError(query.%PrepareMDX(mdx))
    $$$ThrowOnError(query.%Execute())
    Set path="DryShift/"_name_".pivot"
    If ##class(%DeepSee.UserLibrary.Utils).%FolderItemExists(path) {
        $$$ThrowOnError(##class(%DeepSee.UserLibrary.Utils).%DeleteFolderItem(path))
    }
    Set pivot=##class(%DeepSee.Dashboard.Pivot).%New()
    Set pivot.folderName="DryShift",pivot.name=name,pivot.cubeName=cube
    Set pivot.mdx=mdx,pivot.userMDX=mdx,pivot.manualMode=1,pivot.autoExecute=1,pivot.public=1
    $$$ThrowOnError(pivot.%Save())

    Set widget=##class(%DeepSee.Dashboard.Widget).%New()
    Set widget.name=cube,widget.title=name,widget.dataSource=path
    Set widget.type="pivot",widget.subtype=$select(row=0:"barChart",1:"pivot")
    Set widget.homeRowL=row,widget.homeColL=0,widget.rowSpanL=6,widget.colSpanL=12
    Do dashboard.widgets.Insert(widget)
}

/// Run the saved dashboard query so the PDF and the native dashboard share their data.
ClassMethod Rows(pivotName As %String) As %DeepSee.ResultSet
{
    &sql(SELECT mdx INTO :mdx FROM %DeepSee_Dashboard.Pivot WHERE folderName='DryShift' AND name=:pivotName)
    If SQLCODE'=0 Throw ##class(%Exception.General).%New("Missing DryShift pivot "_pivotName)
    Set query=##class(%DeepSee.ResultSet).%New()
    $$$ThrowOnError(query.%PrepareMDX(mdx))
    $$$ThrowOnError(query.%Execute())
    Quit query
}

ClassMethod Forecast() As %DynamicObject
{
    // A weather poll replaces all 12 hours and the issue together.
    Lock +^DryWeatherLock:10 Else  Throw ##class(%Exception.General).%New("Weather feed busy")
    Try {
        Set feed={}.%FromJSON(^DryShift("weather"))
        Set query=..Rows("Outdoor humidity"),hours=[]
        For row=1:1:query.%GetRowCount() {
            Do query.%GetOrdinalLabel(.label,2,row)
            Do hours.%Push([(label(1)),(+query.%GetOrdinalValue(1,row))])
        }
        If hours.%Size()'=12 Throw ##class(%Exception.General).%New("Incomplete humidity pivot")
        Set feed.hours=hours
    } Catch err {
        Lock -^DryWeatherLock
        Throw err
    }
    Lock -^DryWeatherLock
    Quit feed
}

ClassMethod Install() As %Status
{
    Try {
        Set path="DryShift/Monday.dashboard"
        If ##class(%DeepSee.UserLibrary.Utils).%FolderItemExists(path) {
            $$$ThrowOnError(##class(%DeepSee.UserLibrary.Utils).%DeleteFolderItem(path))
        }
        Set dashboard=##class(%DeepSee.Dashboard.Definition).%New()
        Set dashboard.folderName="DryShift",dashboard.name="Monday",dashboard.public=1
        Set dashboard.title="DryShift | Harrisburg",dashboard.gridCols=12,dashboard.gridRows=12
        Do ..AddPivot(dashboard,"Outdoor humidity","DryForecast","SELECT [Measures].[Peak] ON 0, NON EMPTY [ForecastHour].[H1].[Starts].Members ON 1 FROM [DryForecast]",0)
        Do ..AddPivot(dashboard,"Supplier deadlines","DryDeliveries","SELECT {[Measures].[OnTime],[Measures].[MetCount],[Measures].[DueCount]} ON 0, ORDER([Vendor].[H1].[Code].Members,[Measures].[OnTime],BASC) ON 1 FROM [DryDeliveries]",6)
        $$$ThrowOnError(dashboard.%Save())
        Set sc=$$$OK
    } Catch err {
        Set sc=err.AsStatus()
    }
    Quit sc
}
}
