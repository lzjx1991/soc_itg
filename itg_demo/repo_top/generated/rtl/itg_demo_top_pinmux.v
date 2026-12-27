module itg_demo_top_pinmux (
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
  inout  wire pad_uart0,
  inout  wire pad_vdda,
  input  wire ip_gpio0_gpio_out,
  input  wire ip_uart0_uart_tx,
  output wire ip_gpio0_gpio_in,
  output wire ip_uart0_uart_rx
);

  wire [2:0] o_cfg_pad_gpio0_ds;
  wire [1:0] o_cfg_pad_gpio0_pull;
  wire [2:0] o_cfg_pad_gpio1_ds;
  wire [1:0] o_cfg_pad_gpio1_pull;
  wire [2:0] o_cfg_pad_uart0_ds;
  wire [1:0] o_cfg_pad_uart0_pull;
  wire o_sel_a_sel;
  wire o_sel_pad_uart0_sel;
  wire o_bist_mode_bist_mode;

  wire [7:0] cfg_gpio0 = {{3{1'b0}}, {o_cfg_pad_gpio0_pull, o_cfg_pad_gpio0_ds}};
  wire [7:0] cfg_gpio1 = {{3{1'b0}}, {o_cfg_pad_gpio1_pull, o_cfg_pad_gpio1_ds}};
  wire [7:0] cfg_uart0 = {{3{1'b0}}, {o_cfg_pad_uart0_pull, o_cfg_pad_uart0_ds}};

  wire gpio0_dout;
  wire gpio0_oe;
  wire gpio0_ie;
  wire gpio0_din;
  wire gpio1_dout;
  wire gpio1_oe;
  wire gpio1_ie;
  wire gpio1_din;
  wire uart0_dout;
  wire uart0_oe;
  wire uart0_ie;
  wire uart0_din;

  wire bist_active = ((uart0_din == 1'b1));

  wire c_gpio0_n0 = ~bist_active & (o_sel_a_sel == 0);
  wire c_gpio0_n1 = ~bist_active & (o_sel_a_sel == 1);
  wire c_gpio0_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  assign gpio0_dout = (c_gpio0_n0 ? ip_gpio0_gpio_out : 1'b0) | (c_gpio0_n1 ? ip_uart0_uart_tx : 1'b0) | (c_gpio0_b0 ? ip_gpio0_gpio_out : 1'b0);
  assign gpio0_oe = c_gpio0_n0 | c_gpio0_n1 | c_gpio0_b0;
  assign gpio0_ie = ~gpio0_oe;

  wire c_gpio1_n0 = ~bist_active & (o_sel_a_sel == 0);
  wire c_gpio1_n1 = ~bist_active & (o_sel_a_sel == 1);
  wire c_gpio1_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  assign gpio1_dout = 1'b0;
  assign gpio1_oe = 1'b0;
  assign gpio1_ie = ~gpio1_oe;
  assign ip_gpio0_gpio_in = c_gpio1_n0 ? gpio1_din : 1'bz;
  assign ip_uart0_uart_rx = c_gpio1_n1 ? gpio1_din : 1'bz;
  assign ip_gpio0_gpio_in = c_gpio1_b0 ? gpio1_din : 1'bz;

  wire c_uart0_n0 = ~bist_active & (o_sel_pad_uart0_sel == 0);
  wire c_uart0_n1 = ~bist_active & (o_sel_pad_uart0_sel == 1);
  wire c_uart0_b0 = bist_active & (o_bist_mode_bist_mode == 0);
  assign uart0_dout = (c_uart0_n0 ? ip_uart0_uart_tx : 1'b0) | (c_uart0_b0 ? ip_uart0_uart_tx : 1'b0);
  assign uart0_oe = c_uart0_n0 | c_uart0_b0;
  assign uart0_ie = ~uart0_oe;
  assign ip_uart0_uart_rx = c_uart0_n1 ? uart0_din : 1'bz;

  itg_demo_top_pinmux_regs u_regs (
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
    .o_cfg_pad_gpio1_ds(o_cfg_pad_gpio1_ds),
    .o_cfg_pad_gpio1_pull(o_cfg_pad_gpio1_pull),
    .o_cfg_pad_uart0_ds(o_cfg_pad_uart0_ds),
    .o_cfg_pad_uart0_pull(o_cfg_pad_uart0_pull),
    .o_sel_a_sel(o_sel_a_sel),
    .o_sel_pad_uart0_sel(o_sel_pad_uart0_sel),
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

  pad_wrapper #(.CFG_W(8)) u_pad_uart0 (
    .pad(pad_uart0),
    .data_i(uart0_dout),
    .data_o(uart0_din),
    .oe(uart0_oe),
    .ie(uart0_ie),
    .cfg(cfg_uart0)
  );

  ana_pad_wrapper u_pad_vdda (.pad(pad_vdda));

endmodule
