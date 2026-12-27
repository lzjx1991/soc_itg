module demo_soc (
  inout  wire pad_gpio0,
  inout  wire pad_gpio1,
  inout  wire pad_spi0,
  inout  wire pad_tm0,
  inout  wire pad_vdda
);

  wire net_cpu0_pclk;
  wire net_cpu0_presetn;
  wire [7:0] net_cpu0_paddr;
  wire net_cpu0_pselx;
  wire net_cpu0_penable;
  wire net_cpu0_pwrite;
  wire [31:0] net_cpu0_pwdata;
  wire [31:0] net_cpu0_prdata;
  wire net_cpu0_pready;
  wire net_cpu0_pslverr;
  wire net_uart0_irq;
  wire net_sys_ctrl_en_uart0_test_en;
  wire net_status_busy_uart0_irq;

  cpu_core cpu0 (
    .pclk(net_cpu0_pclk),
    .presetn(net_cpu0_presetn),
    .paddr(net_cpu0_paddr),
    .psel(net_cpu0_pselx),
    .penable(net_cpu0_penable),
    .pwrite(net_cpu0_pwrite),
    .pwdata(net_cpu0_pwdata),
    .prdata(net_cpu0_prdata),
    .pready(net_cpu0_pready),
    .pslverr(net_cpu0_pslverr),
    .halt(1'b0),
    .dbg()
  );

  uart uart0 (
    .pclk(net_cpu0_pclk),
    .presetn(net_cpu0_presetn),
    .paddr(net_cpu0_paddr),
    .psel(net_cpu0_pselx),
    .penable(net_cpu0_penable),
    .pwrite(net_cpu0_pwrite),
    .pwdata(net_cpu0_pwdata),
    .prdata(net_cpu0_prdata),
    .pready(net_cpu0_pready),
    .pslverr(net_cpu0_pslverr),
    .irq(net_status_busy_uart0_irq),
    .test_en(net_sys_ctrl_en_uart0_test_en)
  );

  demo_soc_pinmux u_pinmux (
    .pad_gpio0(pad_gpio0),
    .pad_gpio1(pad_gpio1),
    .pad_spi0(pad_spi0),
    .pad_tm0(pad_tm0),
    .pad_vdda(pad_vdda),
    .ip_cpu0_paddr(),
    .ip_uart0_prdata(),
    .ip_cpu0_psel(),
    .ip_uart0_pready(),
    .ip_cpu0_pwrite(),
    .ip_uart0_irq(net_uart0_irq),
    .ip_cpu0_penable(),
    .ip_uart0_pwdata(),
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

  demo_soc_top_regs u_top_regs (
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
    .o_sys_ctrl_en(net_sys_ctrl_en_uart0_test_en),
    .o_sys_ctrl_mode(),
    .i_status_busy(net_status_busy_uart0_irq),
    .o_int_irq(),
    .o_scratch_val()
  );

endmodule
