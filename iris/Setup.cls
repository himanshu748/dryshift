Class Dry.Setup
{
ClassMethod Load() [ Language = python ]
{
    import runpy
    runpy.run_path("/dryshift/iris/load.py")["install"]()
}

ClassMethod Install() As %Status
{
    Try {
        If '$get(^DryShift("loaded")) {
            TSTART
            Do ..Load()
            Set ^DryShift("loaded")=1
            TCOMMIT
        }
        $$$ThrowOnError(##class(%DeepSee.Utils).%BuildCube("DryDeliveries",0,0))
        Set production=##class(Ens.Config.Production).%OpenId("SC.Core.BP.SCDefaultProduction")
        If '$isobject(production.FindItemByConfigName("DryShift Weather")) {
            Set service=##class(Ens.Config.Item).%New()
            Set service.Name="DryShift Weather",service.ClassName="Dry.Weather",service.Enabled=1
            Do production.Items.Insert(service)
            $$$ThrowOnError(production.%Save())
            $$$ThrowOnError(production.SaveToClass())
        }
        $$$ThrowOnError(##class(Ens.Director).UpdateProduction(30))
        Set sc=$$$OK
    } Catch err {
        If $tlevel TROLLBACK
        Set sc=err.AsStatus()
    }
    Quit sc
}
}
