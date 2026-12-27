module demo_soc_pinmux (
  input  wire pclk,
  input  wire presetn,
  input  wire [7:0] paddr,
  input  wire psel,
  input  wire penable,
  input  wire pwrite,
  input  wire [31:0] pwdata,
  input  wire [3:0] pstrb,
  output wire [31:0] prdata,
  output wire pready,
  output wire pslverr,
  input  wire [2:0] pprot,
  output wire err_irq,
  inout  wire pad_gpio0,
  inout  wire pad_gpio1,
  inout  wire pad_spi0,
  inout  wire pad_tm0,
  inout  wire pad_vdda,
  input  wire [7:0] ip_cpu0_paddr,
  input  wire [31:0] ip_uart0_prdata,
  input  wire ip_cpu0_psel,
  input  wire ip_uart0_pready,
  input  wire ip_cpu0_pwrite,
  input  wire ip_uart0_irq,
  input  wire ip_cpu0_penable,
  output wire [31:0] ip_uart0_pwdata,
  output wire ip_cpu0_bist0,
  output wire ip_uart0_bist0,
  output wire ip_cpu0_bist1,
  output wire ip_uart0_bist1,
  output wire ip_cpu0_bist2,
  output wire ip_uart0_bist2,
  output wire ip_cpu0_bist3,
  output wire ip_uart0_bist3
);

  wire [2:0] o_cfg_pad_gpio0_ds;
  wire [1:0] o_cfg_pad_gpio0_pull;
  wire o_cfg_pad_gpio0_schmitt;
  wire [2:0] o_cfg_pad_gpio1_ds;
  wire [1:0] o_cfg_pad_gpio1_pull;
  wire o_cfg_pad_gpio1_schmitt;
  wire [2:0] o_cfg_pad_spi0_ds;
  wire [1:0] o_cfg_pad_spi0_pull;
  wire o_cfg_pad_spi0_schmitt;
  wire [2:0] o_cfg_pad_tm0_ds;
  wire [1:0] o_cfg_pad_tm0_pull;
  wire o_cfg_pad_tm0_schmitt;
  wire o_sel_a_sel;
  wire o_sel_pad_spi0_sel;
  wire o_sel_pad_tm0_sel;
  wire o_bist_mode_bist_mode;

  wire [7:0] cfg_gpio0 = {{2{1'b0}}, {o_cfg_pad_gpio0_schmitt, o_cfg_pad_gpio0_pull, o_cfg_pad_gpio0_ds}};
  wire [7:0] cfg_gpio1 = {{2{1'b0}}, {o_cfg_pad_gpio1_schmitt, o_cfg_pad_gpio1_pull, o_cfg_pad_gpio1_ds}};
  wire [7:0] cfg_spi0 = {{2{1'b0}}, {o_cfg_pad_spi0_schmitt, o_cfg_pad_spi0_pull, o_cfg_pad_spi0_ds}};
  wire [7:0] cfg_tm0 = {{2{1'b0}}, {o_cfg_pad_tm0_schmitt, o_cfg_pad_tm0_pull, o_cfg_pad_tm0_ds}};

  wire bist_active = ((pad_tm0_din == 1'b1));

  wire c_gpio0_n0 = ~bist_active & (o_sel_a_sel == 0);
  wire c_gpio0_n1 = ~bist_active & (o_sel_a_sel == 1);
  wire c_gpio0_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  wire c_gpio0_b1 = bist_active & (o_bist_mode_bist_mode == 1);
  assign gpio0_dout = (c_gpio0_n0 ? ip_cpu0_paddr : 1'b0) | (c_gpio0_n1 ? ip_uart0_prdata : 1'b0);
  assign gpio0_oe = c_gpio0_n0 | c_gpio0_n1;
  assign gpio0_ie = ~gpio0_oe;
  assign ip_cpu0_bist0 = c_gpio0_b0 ? gpio0_din : 1'bz;
  assign ip_uart0_bist0 = c_gpio0_b1 ? gpio0_din : 1'bz;

  wire c_gpio1_n0 = ~bist_active & (o_sel_a_sel == 0);
  wire c_gpio1_n1 = ~bist_active & (o_sel_a_sel == 1);
  wire c_gpio1_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  wire c_gpio1_b1 = bist_active & (o_bist_mode_bist_mode == 1);
  assign gpio1_dout = (c_gpio1_n0 ? ip_cpu0_psel : 1'b0) | (c_gpio1_n1 ? ip_uart0_pready : 1'b0);
  assign gpio1_oe = c_gpio1_n0 | c_gpio1_n1;
  assign gpio1_ie = ~gpio1_oe;
  assign ip_cpu0_bist1 = c_gpio1_b0 ? gpio1_din : 1'bz;
  assign ip_uart0_bist1 = c_gpio1_b1 ? gpio1_din : 1'bz;

  wire c_spi0_n0 = ~bist_active & (o_sel_pad_spi0_sel == 0);
  wire c_spi0_n1 = ~bist_active & (o_sel_pad_spi0_sel == 1);
  wire c_spi0_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  wire c_spi0_b1 = bist_active & (o_bist_mode_bist_mode == 1);
  assign spi0_dout = (c_spi0_n0 ? ip_cpu0_pwrite : 1'b0) | (c_spi0_n1 ? ip_uart0_irq : 1'b0);
  assign spi0_oe = c_spi0_n0 | c_spi0_n1;
  assign spi0_ie = ~spi0_oe;
  assign ip_cpu0_bist2 = c_spi0_b0 ? spi0_din : 1'bz;
  assign ip_uart0_bist2 = c_spi0_b1 ? spi0_din : 1'bz;

  wire c_tm0_n0 = ~bist_active & (o_sel_pad_tm0_sel == 0);
  wire c_tm0_n1 = ~bist_active & (o_sel_pad_tm0_sel == 1);
  wire c_tm0_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  wire c_tm0_b1 = bist_active & (o_bist_mode_bist_mode == 1);
  assign tm0_dout = (c_tm0_n0 ? ip_cpu0_penable : 1'b0);
  assign tm0_oe = c_tm0_n0;
  assign tm0_ie = ~tm0_oe;
  assign ip_uart0_pwdata = c_tm0_n1 ? tm0_din : 32'bz;
  assign ip_cpu0_bist3 = c_tm0_b0 ? tm0_din : 1'bz;
  assign ip_uart0_bist3 = c_tm0_b1 ? tm0_din : 1'bz;

  demo_soc_pinmux_regs u_regs (
    .pclk(pclk),
    .presetn(presetn),
    .paddr(paddr),
    .psel(psel),
    .penable(penable),
    .pwrite(pwrite),
    .pwdata(pwdata),
    .pstrb(pstrb),
    .prdata(prdata),
    .pready(pready),
    .pslverr(pslverr),
    .pprot(pprot),
    .err_irq(err_irq),
    .o_cfg_pad_gpio0_ds(o_cfg_pad_gpio0_ds),
    .o_cfg_pad_gpio0_pull(o_cfg_pad_gpio0_pull),
    .o_cfg_pad_gpio0_schmitt(o_cfg_pad_gpio0_schmitt),
    .o_cfg_pad_gpio1_ds(o_cfg_pad_gpio1_ds),
    .o_cfg_pad_gpio1_pull(o_cfg_pad_gpio1_pull),
    .o_cfg_pad_gpio1_schmitt(o_cfg_pad_gpio1_schmitt),
    .o_cfg_pad_spi0_ds(o_cfg_pad_spi0_ds),
    .o_cfg_pad_spi0_pull(o_cfg_pad_spi0_pull),
    .o_cfg_pad_spi0_schmitt(o_cfg_pad_spi0_schmitt),
    .o_cfg_pad_tm0_ds(o_cfg_pad_tm0_ds),
    .o_cfg_pad_tm0_pull(o_cfg_pad_tm0_pull),
    .o_cfg_pad_tm0_schmitt(o_cfg_pad_tm0_schmitt),
    .o_sel_a_sel(o_sel_a_sel),
    .o_sel_pad_spi0_sel(o_sel_pad_spi0_sel),
    .o_sel_pad_tm0_sel(o_sel_pad_tm0_sel),
    .o_bist_mode_bist_mode(o_bist_mode_bist_mode)
  );

  pad_wrapper #(.CFG_W(8)) u_pad_gpio0 (
    .pad(pad_gpio0),
    .data_i(gpio0_dout),
    .data_o(gpio0_din),
    .oe(gpio0_oe),
    .ie(gpio0_ie),
    .cfg(cfg_gpio0)
  );

  pad_wrapper #(.CFG_W(8)) u_pad_gpio1 (
    .pad(pad_gpio1),
    .data_i(gpio1_dout),
    .data_o(gpio1_din),
    .oe(gpio1_oe),
    .ie(gpio1_ie),
    .cfg(cfg_gpio1)
  );

  pad_wrapper #(.CFG_W(8)) u_pad_spi0 (
    .pad(pad_spi0),
    .data_i(spi0_dout),
    .data_o(spi0_din),
    .oe(spi0_oe),
    .ie(spi0_ie),
    .cfg(cfg_spi0)
  );

  pad_wrapper #(.CFG_W(8)) u_pad_tm0 (
    .pad(pad_tm0),
    .data_i(tm0_dout),
    .data_o(tm0_din),
    .oe(tm0_oe),
    .ie(tm0_ie),
    .cfg(cfg_tm0)
  );

  ana_pad_wrapper u_pad_vdda (.pad(pad_vdda));

endmodule
