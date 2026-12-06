namespace MGT2RuntimeMod
{
    /// <summary>
    /// Configuration Manager 按类型名识别此类；Browsable=false 可从 F1 列表隐藏。
    /// </summary>
    public sealed class ConfigurationManagerAttributes
    {
        public bool? Browsable;
        public int? Order;
        public string Category;
        public string DispName;
        public string Description;
    }
}
