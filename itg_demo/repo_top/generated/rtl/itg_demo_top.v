module itg_demo_top (
  inout  wire PAD_GPIO0,
  inout  wire PAD_GPIO1,
  inout  wire PAD_UART0,
  inout  wire PAD_VDDA
);

  wire crg0_clk_core;
  wire crg0_rst_sync;
  wire [31:0] cpu0_m_axi_awaddr;
  wire [7:0] cpu0_m_axi_awlen;
  wire [2:0] cpu0_m_axi_awsize;
  wire [1:0] cpu0_m_axi_awburst;
  wire cpu0_m_axi_awvalid;
  wire [63:0] cpu0_m_axi_wdata;
  wire [7:0] cpu0_m_axi_wstrb;
  wire cpu0_m_axi_wlast;
  wire cpu0_m_axi_wvalid;
  wire [31:0] cpu0_m_axi_araddr;
  wire [7:0] cpu0_m_axi_arlen;
  wire [2:0] cpu0_m_axi_arsize;
  wire [1:0] cpu0_m_axi_arburst;
  wire cpu0_m_axi_arvalid;
  wire cpu0_m_axi_bready;
  wire cpu0_m_axi_rready;
  wire cpu0_m_axi_awready;
  wire cpu0_m_axi_wready;
  wire [1:0] cpu0_m_axi_bresp;
  wire cpu0_m_axi_bvalid;
  wire cpu0_m_axi_arready;
  wire [63:0] cpu0_m_axi_rdata;
  wire [1:0] cpu0_m_axi_rresp;
  wire cpu0_m_axi_rlast;
  wire cpu0_m_axi_rvalid;
  wire [31:0] axi_ic_m_axi0_awaddr;
  wire [7:0] axi_ic_m_axi0_awlen;
  wire [2:0] axi_ic_m_axi0_awsize;
  wire [1:0] axi_ic_m_axi0_awburst;
  wire axi_ic_m_axi0_awvalid;
  wire [63:0] axi_ic_m_axi0_wdata;
  wire [7:0] axi_ic_m_axi0_wstrb;
  wire axi_ic_m_axi0_wlast;
  wire axi_ic_m_axi0_wvalid;
  wire [31:0] axi_ic_m_axi0_araddr;
  wire [7:0] axi_ic_m_axi0_arlen;
  wire [2:0] axi_ic_m_axi0_arsize;
  wire [1:0] axi_ic_m_axi0_arburst;
  wire axi_ic_m_axi0_arvalid;
  wire axi_ic_m_axi0_bready;
  wire axi_ic_m_axi0_rready;
  wire axi_ic_m_axi0_awready;
  wire axi_ic_m_axi0_wready;
  wire [1:0] axi_ic_m_axi0_bresp;
  wire axi_ic_m_axi0_bvalid;
  wire axi_ic_m_axi0_arready;
  wire [63:0] axi_ic_m_axi0_rdata;
  wire [1:0] axi_ic_m_axi0_rresp;
  wire axi_ic_m_axi0_rlast;
  wire axi_ic_m_axi0_rvalid;
  wire [31:0] axi2ahb_m_ahb_haddr;
  wire [1:0] axi2ahb_m_ahb_htrans;
  wire axi2ahb_m_ahb_hwrite;
  wire [2:0] axi2ahb_m_ahb_hsize;
  wire [2:0] axi2ahb_m_ahb_hburst;
  wire [31:0] axi2ahb_m_ahb_hwdata;
  wire axi2ahb_m_ahb_hsel;
  wire [31:0] axi2ahb_m_ahb_hrdata;
  wire axi2ahb_m_ahb_hready;
  wire axi2ahb_m_ahb_hresp;
  wire [31:0] axi_ic_m_axi1_awaddr;
  wire [7:0] axi_ic_m_axi1_awlen;
  wire [2:0] axi_ic_m_axi1_awsize;
  wire [1:0] axi_ic_m_axi1_awburst;
  wire axi_ic_m_axi1_awvalid;
  wire [63:0] axi_ic_m_axi1_wdata;
  wire [7:0] axi_ic_m_axi1_wstrb;
  wire axi_ic_m_axi1_wlast;
  wire axi_ic_m_axi1_wvalid;
  wire [31:0] axi_ic_m_axi1_araddr;
  wire [7:0] axi_ic_m_axi1_arlen;
  wire [2:0] axi_ic_m_axi1_arsize;
  wire [1:0] axi_ic_m_axi1_arburst;
  wire axi_ic_m_axi1_arvalid;
  wire axi_ic_m_axi1_bready;
  wire axi_ic_m_axi1_rready;
  wire axi_ic_m_axi1_awready;
  wire axi_ic_m_axi1_wready;
  wire [1:0] axi_ic_m_axi1_bresp;
  wire axi_ic_m_axi1_bvalid;
  wire axi_ic_m_axi1_arready;
  wire [63:0] axi_ic_m_axi1_rdata;
  wire [1:0] axi_ic_m_axi1_rresp;
  wire axi_ic_m_axi1_rlast;
  wire axi_ic_m_axi1_rvalid;
  wire [31:0] axi2apb_m_apb0_paddr;
  wire axi2apb_m_apb0_pselx;
  wire axi2apb_m_apb0_penable;
  wire axi2apb_m_apb0_pwrite;
  wire [31:0] axi2apb_m_apb0_pwdata;
  wire [31:0] axi2apb_m_apb0_prdata;
  wire axi2apb_m_apb0_pready;
  wire axi2apb_m_apb0_pslverr;
  wire [31:0] axi2apb_m_apb1_paddr;
  wire axi2apb_m_apb1_pselx;
  wire axi2apb_m_apb1_penable;
  wire axi2apb_m_apb1_pwrite;
  wire [31:0] axi2apb_m_apb1_pwdata;
  wire [31:0] axi2apb_m_apb1_prdata;
  wire axi2apb_m_apb1_pready;
  wire axi2apb_m_apb1_pslverr;
  wire [31:0] axi_ic_m_axi2_awaddr;
  wire [7:0] axi_ic_m_axi2_awlen;
  wire [2:0] axi_ic_m_axi2_awsize;
  wire [1:0] axi_ic_m_axi2_awburst;
  wire axi_ic_m_axi2_awvalid;
  wire [63:0] axi_ic_m_axi2_wdata;
  wire [7:0] axi_ic_m_axi2_wstrb;
  wire axi_ic_m_axi2_wlast;
  wire axi_ic_m_axi2_wvalid;
  wire [31:0] axi_ic_m_axi2_araddr;
  wire [7:0] axi_ic_m_axi2_arlen;
  wire [2:0] axi_ic_m_axi2_arsize;
  wire [1:0] axi_ic_m_axi2_arburst;
  wire axi_ic_m_axi2_arvalid;
  wire axi_ic_m_axi2_bready;
  wire axi_ic_m_axi2_rready;
  wire axi_ic_m_axi2_awready;
  wire axi_ic_m_axi2_wready;
  wire [1:0] axi_ic_m_axi2_bresp;
  wire axi_ic_m_axi2_bvalid;
  wire axi_ic_m_axi2_arready;
  wire [63:0] axi_ic_m_axi2_rdata;
  wire [1:0] axi_ic_m_axi2_rresp;
  wire axi_ic_m_axi2_rlast;
  wire axi_ic_m_axi2_rvalid;
  wire [63:0] dma0_m_axis_tdata;
  wire dma0_m_axis_tvalid;
  wire dma0_m_axis_tlast;
  wire [7:0] dma0_m_axis_tkeep;
  wire [7:0] dma0_m_axis_tstrb;
  wire dma0_m_axis_tready;
  wire glue0_i;
  wire uart0_ctrl_in;
  wire gpio0_gpio_out;
  wire uart0_uart_tx;
  wire gpio0_gpio_in;
  wire uart0_uart_rx;
  wire sys_ctrl_en_uart0_test_en;
  wire status_ready_uart0_status_out;

  cpu cpu0 (
    .m_axi_awaddr(cpu0_m_axi_awaddr),
    .m_axi_awlen(cpu0_m_axi_awlen),
    .m_axi_awsize(cpu0_m_axi_awsize),
    .m_axi_awburst(cpu0_m_axi_awburst),
    .m_axi_awvalid(cpu0_m_axi_awvalid),
    .m_axi_wdata(cpu0_m_axi_wdata),
    .m_axi_wstrb(cpu0_m_axi_wstrb),
    .m_axi_wlast(cpu0_m_axi_wlast),
    .m_axi_wvalid(cpu0_m_axi_wvalid),
    .m_axi_araddr(cpu0_m_axi_araddr),
    .m_axi_arlen(cpu0_m_axi_arlen),
    .m_axi_arsize(cpu0_m_axi_arsize),
    .m_axi_arburst(cpu0_m_axi_arburst),
    .m_axi_arvalid(cpu0_m_axi_arvalid),
    .m_axi_bready(cpu0_m_axi_bready),
    .m_axi_rready(cpu0_m_axi_rready),
    .m_axi_awready(cpu0_m_axi_awready),
    .m_axi_wready(cpu0_m_axi_wready),
    .m_axi_bresp(cpu0_m_axi_bresp),
    .m_axi_bvalid(cpu0_m_axi_bvalid),
    .m_axi_arready(cpu0_m_axi_arready),
    .m_axi_rdata(cpu0_m_axi_rdata),
    .m_axi_rresp(cpu0_m_axi_rresp),
    .m_axi_rlast(cpu0_m_axi_rlast),
    .m_axi_rvalid(cpu0_m_axi_rvalid),
    .m_axi_aclk(crg0_clk_core),
    .m_axi_aresetn(crg0_rst_sync),
    .ctrl_out(glue0_i),
    .dbg(),
    .test_en(1'b0)
  );

  axi_ic axi_ic (
    .s_axi_awaddr(cpu0_m_axi_awaddr),
    .s_axi_awlen(cpu0_m_axi_awlen),
    .s_axi_awsize(cpu0_m_axi_awsize),
    .s_axi_awburst(cpu0_m_axi_awburst),
    .s_axi_awvalid(cpu0_m_axi_awvalid),
    .s_axi_wdata(cpu0_m_axi_wdata),
    .s_axi_wstrb(cpu0_m_axi_wstrb),
    .s_axi_wlast(cpu0_m_axi_wlast),
    .s_axi_wvalid(cpu0_m_axi_wvalid),
    .s_axi_araddr(cpu0_m_axi_araddr),
    .s_axi_arlen(cpu0_m_axi_arlen),
    .s_axi_arsize(cpu0_m_axi_arsize),
    .s_axi_arburst(cpu0_m_axi_arburst),
    .s_axi_arvalid(cpu0_m_axi_arvalid),
    .s_axi_bready(cpu0_m_axi_bready),
    .s_axi_rready(cpu0_m_axi_rready),
    .s_axi_awready(cpu0_m_axi_awready),
    .s_axi_wready(cpu0_m_axi_wready),
    .s_axi_bresp(cpu0_m_axi_bresp),
    .s_axi_bvalid(cpu0_m_axi_bvalid),
    .s_axi_arready(cpu0_m_axi_arready),
    .s_axi_rdata(cpu0_m_axi_rdata),
    .s_axi_rresp(cpu0_m_axi_rresp),
    .s_axi_rlast(cpu0_m_axi_rlast),
    .s_axi_rvalid(cpu0_m_axi_rvalid),
    .s_axi_aclk(crg0_clk_core),
    .s_axi_aresetn(crg0_rst_sync),
    .m_axi0_awaddr(axi_ic_m_axi0_awaddr),
    .m_axi0_awlen(axi_ic_m_axi0_awlen),
    .m_axi0_awsize(axi_ic_m_axi0_awsize),
    .m_axi0_awburst(axi_ic_m_axi0_awburst),
    .m_axi0_awvalid(axi_ic_m_axi0_awvalid),
    .m_axi0_wdata(axi_ic_m_axi0_wdata),
    .m_axi0_wstrb(axi_ic_m_axi0_wstrb),
    .m_axi0_wlast(axi_ic_m_axi0_wlast),
    .m_axi0_wvalid(axi_ic_m_axi0_wvalid),
    .m_axi0_araddr(axi_ic_m_axi0_araddr),
    .m_axi0_arlen(axi_ic_m_axi0_arlen),
    .m_axi0_arsize(axi_ic_m_axi0_arsize),
    .m_axi0_arburst(axi_ic_m_axi0_arburst),
    .m_axi0_arvalid(axi_ic_m_axi0_arvalid),
    .m_axi0_bready(axi_ic_m_axi0_bready),
    .m_axi0_rready(axi_ic_m_axi0_rready),
    .m_axi0_awready(axi_ic_m_axi0_awready),
    .m_axi0_wready(axi_ic_m_axi0_wready),
    .m_axi0_bresp(axi_ic_m_axi0_bresp),
    .m_axi0_bvalid(axi_ic_m_axi0_bvalid),
    .m_axi0_arready(axi_ic_m_axi0_arready),
    .m_axi0_rdata(axi_ic_m_axi0_rdata),
    .m_axi0_rresp(axi_ic_m_axi0_rresp),
    .m_axi0_rlast(axi_ic_m_axi0_rlast),
    .m_axi0_rvalid(axi_ic_m_axi0_rvalid),
    .m_axi0_aclk(crg0_clk_core),
    .m_axi0_aresetn(crg0_rst_sync),
    .m_axi1_awaddr(axi_ic_m_axi1_awaddr),
    .m_axi1_awlen(axi_ic_m_axi1_awlen),
    .m_axi1_awsize(axi_ic_m_axi1_awsize),
    .m_axi1_awburst(axi_ic_m_axi1_awburst),
    .m_axi1_awvalid(axi_ic_m_axi1_awvalid),
    .m_axi1_wdata(axi_ic_m_axi1_wdata),
    .m_axi1_wstrb(axi_ic_m_axi1_wstrb),
    .m_axi1_wlast(axi_ic_m_axi1_wlast),
    .m_axi1_wvalid(axi_ic_m_axi1_wvalid),
    .m_axi1_araddr(axi_ic_m_axi1_araddr),
    .m_axi1_arlen(axi_ic_m_axi1_arlen),
    .m_axi1_arsize(axi_ic_m_axi1_arsize),
    .m_axi1_arburst(axi_ic_m_axi1_arburst),
    .m_axi1_arvalid(axi_ic_m_axi1_arvalid),
    .m_axi1_bready(axi_ic_m_axi1_bready),
    .m_axi1_rready(axi_ic_m_axi1_rready),
    .m_axi1_awready(axi_ic_m_axi1_awready),
    .m_axi1_wready(axi_ic_m_axi1_wready),
    .m_axi1_bresp(axi_ic_m_axi1_bresp),
    .m_axi1_bvalid(axi_ic_m_axi1_bvalid),
    .m_axi1_arready(axi_ic_m_axi1_arready),
    .m_axi1_rdata(axi_ic_m_axi1_rdata),
    .m_axi1_rresp(axi_ic_m_axi1_rresp),
    .m_axi1_rlast(axi_ic_m_axi1_rlast),
    .m_axi1_rvalid(axi_ic_m_axi1_rvalid),
    .m_axi1_aclk(crg0_clk_core),
    .m_axi1_aresetn(crg0_rst_sync),
    .m_axi2_awaddr(axi_ic_m_axi2_awaddr),
    .m_axi2_awlen(axi_ic_m_axi2_awlen),
    .m_axi2_awsize(axi_ic_m_axi2_awsize),
    .m_axi2_awburst(axi_ic_m_axi2_awburst),
    .m_axi2_awvalid(axi_ic_m_axi2_awvalid),
    .m_axi2_wdata(axi_ic_m_axi2_wdata),
    .m_axi2_wstrb(axi_ic_m_axi2_wstrb),
    .m_axi2_wlast(axi_ic_m_axi2_wlast),
    .m_axi2_wvalid(axi_ic_m_axi2_wvalid),
    .m_axi2_araddr(axi_ic_m_axi2_araddr),
    .m_axi2_arlen(axi_ic_m_axi2_arlen),
    .m_axi2_arsize(axi_ic_m_axi2_arsize),
    .m_axi2_arburst(axi_ic_m_axi2_arburst),
    .m_axi2_arvalid(axi_ic_m_axi2_arvalid),
    .m_axi2_bready(axi_ic_m_axi2_bready),
    .m_axi2_rready(axi_ic_m_axi2_rready),
    .m_axi2_awready(axi_ic_m_axi2_awready),
    .m_axi2_wready(axi_ic_m_axi2_wready),
    .m_axi2_bresp(axi_ic_m_axi2_bresp),
    .m_axi2_bvalid(axi_ic_m_axi2_bvalid),
    .m_axi2_arready(axi_ic_m_axi2_arready),
    .m_axi2_rdata(axi_ic_m_axi2_rdata),
    .m_axi2_rresp(axi_ic_m_axi2_rresp),
    .m_axi2_rlast(axi_ic_m_axi2_rlast),
    .m_axi2_rvalid(axi_ic_m_axi2_rvalid),
    .m_axi2_aclk(crg0_clk_core),
    .m_axi2_aresetn(crg0_rst_sync)
  );

  axi2ahb axi2ahb (
    .s_axi_awaddr(axi_ic_m_axi0_awaddr),
    .s_axi_awlen(axi_ic_m_axi0_awlen),
    .s_axi_awsize(axi_ic_m_axi0_awsize),
    .s_axi_awburst(axi_ic_m_axi0_awburst),
    .s_axi_awvalid(axi_ic_m_axi0_awvalid),
    .s_axi_wdata(axi_ic_m_axi0_wdata),
    .s_axi_wstrb(axi_ic_m_axi0_wstrb),
    .s_axi_wlast(axi_ic_m_axi0_wlast),
    .s_axi_wvalid(axi_ic_m_axi0_wvalid),
    .s_axi_araddr(axi_ic_m_axi0_araddr),
    .s_axi_arlen(axi_ic_m_axi0_arlen),
    .s_axi_arsize(axi_ic_m_axi0_arsize),
    .s_axi_arburst(axi_ic_m_axi0_arburst),
    .s_axi_arvalid(axi_ic_m_axi0_arvalid),
    .s_axi_bready(axi_ic_m_axi0_bready),
    .s_axi_rready(axi_ic_m_axi0_rready),
    .s_axi_awready(axi_ic_m_axi0_awready),
    .s_axi_wready(axi_ic_m_axi0_wready),
    .s_axi_bresp(axi_ic_m_axi0_bresp),
    .s_axi_bvalid(axi_ic_m_axi0_bvalid),
    .s_axi_arready(axi_ic_m_axi0_arready),
    .s_axi_rdata(axi_ic_m_axi0_rdata),
    .s_axi_rresp(axi_ic_m_axi0_rresp),
    .s_axi_rlast(axi_ic_m_axi0_rlast),
    .s_axi_rvalid(axi_ic_m_axi0_rvalid),
    .s_axi_aclk(crg0_clk_core),
    .s_axi_aresetn(crg0_rst_sync),
    .m_ahb_haddr(axi2ahb_m_ahb_haddr),
    .m_ahb_htrans(axi2ahb_m_ahb_htrans),
    .m_ahb_hwrite(axi2ahb_m_ahb_hwrite),
    .m_ahb_hsize(axi2ahb_m_ahb_hsize),
    .m_ahb_hburst(axi2ahb_m_ahb_hburst),
    .m_ahb_hwdata(axi2ahb_m_ahb_hwdata),
    .m_ahb_hsel(axi2ahb_m_ahb_hsel),
    .m_ahb_hrdata(axi2ahb_m_ahb_hrdata),
    .m_ahb_hready(axi2ahb_m_ahb_hready),
    .m_ahb_hresp(axi2ahb_m_ahb_hresp),
    .m_ahb_hclk(crg0_clk_core),
    .m_ahb_hresetn(crg0_rst_sync)
  );

  ahb_sram ahb_sram (
    .s_ahb_haddr(axi2ahb_m_ahb_haddr),
    .s_ahb_htrans(axi2ahb_m_ahb_htrans),
    .s_ahb_hwrite(axi2ahb_m_ahb_hwrite),
    .s_ahb_hsize(axi2ahb_m_ahb_hsize),
    .s_ahb_hburst(axi2ahb_m_ahb_hburst),
    .s_ahb_hwdata(axi2ahb_m_ahb_hwdata),
    .s_ahb_hsel(axi2ahb_m_ahb_hsel),
    .s_ahb_hrdata(axi2ahb_m_ahb_hrdata),
    .s_ahb_hready(axi2ahb_m_ahb_hready),
    .s_ahb_hresp(axi2ahb_m_ahb_hresp),
    .s_ahb_hclk(crg0_clk_core),
    .s_ahb_hresetn(crg0_rst_sync)
  );

  axi2apb axi2apb (
    .s_axi_awaddr(axi_ic_m_axi1_awaddr),
    .s_axi_awlen(axi_ic_m_axi1_awlen),
    .s_axi_awsize(axi_ic_m_axi1_awsize),
    .s_axi_awburst(axi_ic_m_axi1_awburst),
    .s_axi_awvalid(axi_ic_m_axi1_awvalid),
    .s_axi_wdata(axi_ic_m_axi1_wdata),
    .s_axi_wstrb(axi_ic_m_axi1_wstrb),
    .s_axi_wlast(axi_ic_m_axi1_wlast),
    .s_axi_wvalid(axi_ic_m_axi1_wvalid),
    .s_axi_araddr(axi_ic_m_axi1_araddr),
    .s_axi_arlen(axi_ic_m_axi1_arlen),
    .s_axi_arsize(axi_ic_m_axi1_arsize),
    .s_axi_arburst(axi_ic_m_axi1_arburst),
    .s_axi_arvalid(axi_ic_m_axi1_arvalid),
    .s_axi_bready(axi_ic_m_axi1_bready),
    .s_axi_rready(axi_ic_m_axi1_rready),
    .s_axi_awready(axi_ic_m_axi1_awready),
    .s_axi_wready(axi_ic_m_axi1_wready),
    .s_axi_bresp(axi_ic_m_axi1_bresp),
    .s_axi_bvalid(axi_ic_m_axi1_bvalid),
    .s_axi_arready(axi_ic_m_axi1_arready),
    .s_axi_rdata(axi_ic_m_axi1_rdata),
    .s_axi_rresp(axi_ic_m_axi1_rresp),
    .s_axi_rlast(axi_ic_m_axi1_rlast),
    .s_axi_rvalid(axi_ic_m_axi1_rvalid),
    .s_axi_aclk(crg0_clk_core),
    .s_axi_aresetn(crg0_rst_sync),
    .m_apb0_paddr(axi2apb_m_apb0_paddr),
    .m_apb0_pselx(axi2apb_m_apb0_pselx),
    .m_apb0_penable(axi2apb_m_apb0_penable),
    .m_apb0_pwrite(axi2apb_m_apb0_pwrite),
    .m_apb0_pwdata(axi2apb_m_apb0_pwdata),
    .m_apb0_prdata(axi2apb_m_apb0_prdata),
    .m_apb0_pready(axi2apb_m_apb0_pready),
    .m_apb0_pslverr(axi2apb_m_apb0_pslverr),
    .m_apb0_pclk(crg0_clk_core),
    .m_apb0_presetn(crg0_rst_sync),
    .m_apb1_paddr(axi2apb_m_apb1_paddr),
    .m_apb1_pselx(axi2apb_m_apb1_pselx),
    .m_apb1_penable(axi2apb_m_apb1_penable),
    .m_apb1_pwrite(axi2apb_m_apb1_pwrite),
    .m_apb1_pwdata(axi2apb_m_apb1_pwdata),
    .m_apb1_prdata(axi2apb_m_apb1_prdata),
    .m_apb1_pready(axi2apb_m_apb1_pready),
    .m_apb1_pslverr(axi2apb_m_apb1_pslverr),
    .m_apb1_pclk(crg0_clk_core),
    .m_apb1_presetn(crg0_rst_sync)
  );

  uart uart0 (
    .s_apb_paddr(axi2apb_m_apb0_paddr),
    .s_apb_pselx(axi2apb_m_apb0_pselx),
    .s_apb_penable(axi2apb_m_apb0_penable),
    .s_apb_pwrite(axi2apb_m_apb0_pwrite),
    .s_apb_pwdata(axi2apb_m_apb0_pwdata),
    .s_apb_prdata(axi2apb_m_apb0_prdata),
    .s_apb_pready(axi2apb_m_apb0_pready),
    .s_apb_pslverr(axi2apb_m_apb0_pslverr),
    .s_apb_pclk(crg0_clk_core),
    .s_apb_presetn(crg0_rst_sync),
    .uart_tx(uart0_uart_tx),
    .uart_rx(uart0_uart_rx),
    .ctrl_in(uart0_ctrl_in),
    .test_en(sys_ctrl_en_uart0_test_en),
    .status_out(status_ready_uart0_status_out)
  );

  gpio gpio0 (
    .s_apb_paddr(axi2apb_m_apb1_paddr),
    .s_apb_pselx(axi2apb_m_apb1_pselx),
    .s_apb_penable(axi2apb_m_apb1_penable),
    .s_apb_pwrite(axi2apb_m_apb1_pwrite),
    .s_apb_pwdata(axi2apb_m_apb1_pwdata),
    .s_apb_prdata(axi2apb_m_apb1_prdata),
    .s_apb_pready(axi2apb_m_apb1_pready),
    .s_apb_pslverr(axi2apb_m_apb1_pslverr),
    .s_apb_pclk(crg0_clk_core),
    .s_apb_presetn(crg0_rst_sync),
    .gpio_out(gpio0_gpio_out),
    .gpio_in(gpio0_gpio_in)
  );

  dma dma0 (
    .s_axi_awaddr(axi_ic_m_axi2_awaddr),
    .s_axi_awlen(axi_ic_m_axi2_awlen),
    .s_axi_awsize(axi_ic_m_axi2_awsize),
    .s_axi_awburst(axi_ic_m_axi2_awburst),
    .s_axi_awvalid(axi_ic_m_axi2_awvalid),
    .s_axi_wdata(axi_ic_m_axi2_wdata),
    .s_axi_wstrb(axi_ic_m_axi2_wstrb),
    .s_axi_wlast(axi_ic_m_axi2_wlast),
    .s_axi_wvalid(axi_ic_m_axi2_wvalid),
    .s_axi_araddr(axi_ic_m_axi2_araddr),
    .s_axi_arlen(axi_ic_m_axi2_arlen),
    .s_axi_arsize(axi_ic_m_axi2_arsize),
    .s_axi_arburst(axi_ic_m_axi2_arburst),
    .s_axi_arvalid(axi_ic_m_axi2_arvalid),
    .s_axi_bready(axi_ic_m_axi2_bready),
    .s_axi_rready(axi_ic_m_axi2_rready),
    .s_axi_awready(axi_ic_m_axi2_awready),
    .s_axi_wready(axi_ic_m_axi2_wready),
    .s_axi_bresp(axi_ic_m_axi2_bresp),
    .s_axi_bvalid(axi_ic_m_axi2_bvalid),
    .s_axi_arready(axi_ic_m_axi2_arready),
    .s_axi_rdata(axi_ic_m_axi2_rdata),
    .s_axi_rresp(axi_ic_m_axi2_rresp),
    .s_axi_rlast(axi_ic_m_axi2_rlast),
    .s_axi_rvalid(axi_ic_m_axi2_rvalid),
    .s_axi_aclk(crg0_clk_core),
    .s_axi_aresetn(crg0_rst_sync),
    .m_axis_tdata(dma0_m_axis_tdata),
    .m_axis_tvalid(dma0_m_axis_tvalid),
    .m_axis_tlast(dma0_m_axis_tlast),
    .m_axis_tkeep(dma0_m_axis_tkeep),
    .m_axis_tstrb(dma0_m_axis_tstrb),
    .m_axis_tready(dma0_m_axis_tready),
    .m_axis_aclk(crg0_clk_core),
    .m_axis_aresetn(crg0_rst_sync)
  );

  stream_sink stream_sink0 (
    .s_axis_tdata(dma0_m_axis_tdata),
    .s_axis_tvalid(dma0_m_axis_tvalid),
    .s_axis_tlast(dma0_m_axis_tlast),
    .s_axis_tkeep(dma0_m_axis_tkeep),
    .s_axis_tstrb(dma0_m_axis_tstrb),
    .s_axis_tready(dma0_m_axis_tready),
    .s_axis_aclk(crg0_clk_core),
    .s_axis_aresetn(crg0_rst_sync)
  );

  glue glue0 (
    .i(glue0_i),
    .o(uart0_ctrl_in)
  );

  crg_top crg0 (
    .clk(),
    .rst_n(),
    .pclk(),
    .preset_n(),
    .psel(),
    .penable(),
    .pwrite(),
    .paddr(),
    .pwdata(),
    .prdata(),
    .pready(),
    .clk_core(crg0_clk_core),
    .rst_sync(crg0_rst_sync)
  );

  itg_demo_top_pinmux u_pinmux (
    .pad_gpio0(PAD_GPIO0),
    .pad_gpio1(PAD_GPIO1),
    .pad_uart0(PAD_UART0),
    .pad_vdda(PAD_VDDA),
    .ip_gpio0_gpio_out(gpio0_gpio_out),
    .ip_uart0_uart_tx(uart0_uart_tx),
    .ip_gpio0_gpio_in(gpio0_gpio_in),
    .ip_uart0_uart_rx(uart0_uart_rx),
    .pclk(),
    .presetn(),
    .paddr(),
    .psel(),
    .penable(),
    .pwrite(),
    .pwdata(),
    .pstrb(),
    .prdata(),
    .pready(),
    .pslverr(),
    .pprot(),
    .err_irq()
  );

  itg_demo_top_top_regs u_top_regs (
    .pclk(),
    .presetn(),
    .paddr(),
    .psel(),
    .penable(),
    .pwrite(),
    .pwdata(),
    .pstrb(),
    .prdata(),
    .pready(),
    .pslverr(),
    .pprot(),
    .err_irq(),
    .o_sys_ctrl_en(sys_ctrl_en_uart0_test_en),
    .i_status_ready(status_ready_uart0_status_out),
    .o_scratch_val()
  );

endmodule
