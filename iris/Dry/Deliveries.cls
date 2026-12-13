Class Dry.Deliveries Extends %DeepSee.CubeDefinition [ DependsOn = Dry.Receipt ]
{
XData Cube [ XMLNamespace = "http://www.intersystems.com/deepsee" ]
{
<cube xmlns="http://www.intersystems.com/deepsee" name="DryDeliveries" sourceClass="Dry.Receipt">
  <dimension name="Vendor">
    <hierarchy name="H1"><level name="Code" sourceProperty="Vendor"/></hierarchy>
  </dimension>
  <measure name="DueCount" sourceProperty="Due" aggregate="SUM"/>
  <measure name="MetCount" sourceProperty="InTime" aggregate="SUM"/>
  <calculatedMember name="OnTime" dimension="MEASURES" valueExpression="100 * [Measures].[MetCount] / [Measures].[DueCount]" formatString="0.00"/>
</cube>
}
}
