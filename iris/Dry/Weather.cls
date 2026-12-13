Class Dry.Weather Extends Ens.BusinessService
{
Method OnProcessInput(input As Ens.StringContainer, Output output As Ens.StringContainer) As %Status
{
    Set output=##class(Ens.StringContainer).%New()
    Lock +^DryWeatherLock:10 Else  Quit $$$ERROR($$$GeneralError,"Weather feed busy")
    Try {
        Set feed={}.%FromJSON(input.StringValue)
        If feed.hours.%Size()'=12 Throw ##class(%Exception.General).%New("Expected 12 forecast hours")
        Set definition=##class(SC.Core.API.KPI.KpiApiImpl).GetKpiDefinitionByName("DryPeakRH")
        Set site="LOC-WARE-001"
        TSTART
        &sql(DELETE FROM Dry."Hour")
        If SQLCODE<0 Throw ##class(%Exception.SQL).CreateFromSQLCODE(SQLCODE,$get(%msg))
        For index=0:1:feed.hours.%Size()-1 {
            Set pair=feed.hours.%Get(index)
            Set hour=##class(Dry.Hour).%New()
            Set hour.Warehouse=site,hour.Starts=pair.%Get(0),hour.RH=pair.%Get(1)
            $$$ThrowOnError(hour.%Save())
        }
        TCOMMIT
        $$$ThrowOnError(##class(%DeepSee.Utils).%BuildCube("DryForecast",0,0))
        Set query=##class(%DeepSee.ResultSet).%New()
        Set spec=definition.deepseeKpiSpec
        $$$ThrowOnError(query.%PrepareMDX("SELECT [Measures].["_spec.kpiMeasure_"] ON 0 FROM ["_spec.cube_"]"))
        $$$ThrowOnError(query.%Execute())
        Set peak=query.%GetOrdinalValue(1),limit=+definition.warningThreshold
        If peak="" Throw ##class(%Exception.General).%New("Empty humidity KPI")
        Set feed.peak=peak,feed.threshold=limit
        TSTART
        Set uid="DryShift-"_site
        &sql(SELECT ID INTO :id FROM SC_Data.Issue WHERE uid=:uid)
        If SQLCODE<0 Throw ##class(%Exception.SQL).CreateFromSQLCODE(SQLCODE,$get(%msg))
        Set issue=$select(SQLCODE=0:##class(SC.Data.Issue).%OpenId(id),1:"")
        Set feed.issue=""
        If peak>=limit {
            If '$isobject(issue) Set issue=##class(SC.Data.Issue).%New()
            Set issue.uid=uid,issue.source="NWS",issue.status="open"
            Set issue.triggerType="KPI",issue.triggerObjectId="DryPeakRH"
            Set issue.issueCategory="Humidity",issue.impactedObjectType="Location",issue.impactedObjectId=site
            Set issue.severity=3,issue.urgency=2,issue.closeTime="",issue.resolutionNote="",issue.resolutionType=""
            Set issue.description="Outdoor humidity up to "_peak_"%. Check exposed racks and stage a dry-room move."
            Set evidence={"forecast":(feed.updated),"source":(feed.source),"peak":(peak),"limit":(limit),"mode":(feed.mode)}
            Set issue.issueData=evidence.%ToJSON(),feed.issue=uid
            $$$ThrowOnError(issue.%Save())
        } ElseIf $isobject(issue),issue.status="open" {
            Set issue.status="closed",issue.closeTime=$zdatetime($horolog,3)
            Set issue.resolutionType="noLongerValid",issue.resolutionNote="Forecast below threshold"
            $$$ThrowOnError(issue.%Save())
        }
        Set output.StringValue=feed.%ToJSON(),^DryShift("weather")=output.StringValue
        TCOMMIT
        Set sc=$$$OK
    } Catch err {
        If $tlevel TROLLBACK
        Set sc=err.AsStatus()
    }
    Lock -^DryWeatherLock
    Quit sc
}
}
